"""Evaluate a model: ask every image its product's ten questions through a vLLM server.

The model must already be served (``scripts/serve_model.sh <model>``). One image
and one question go in each request. Every answer is appended to
``results/responses/<model>/<run>.jsonl`` as one JSON line, so a run can be
stopped and restarted: answers already saved without an error are skipped.

Choose which images to evaluate with ``--subset``:

    original    the 110 original photos only (no augmentation)
    augmented   only the 24 lighting augmentations of each photo
    all         both (default); the analysis compares each augmentation with its original

Examples:

    python -m ambiencebench evaluate qwen                              # original + augmented -> full.jsonl
    python -m ambiencebench evaluate qwen --subset original            # originals only       -> original.jsonl
    python -m ambiencebench evaluate qwen --subset augmented           # augmentations only   -> augmented.jsonl
    python -m ambiencebench evaluate qwen --run pilot --photos milk__normal         # one photo, 25 images
    python -m ambiencebench evaluate qwen --run repeatability --subset original --repeats 3
    python -m ambiencebench evaluate qwen --dry-run                    # print the prompts, send nothing

Prompt rules: the sheet's correct answer, trap answer and key detail never go
into a prompt. The system message is fixed; the user message is the shopper's
goal (when the sheet has one), the question, and a fixed answer line per format.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import re
import time
from collections import defaultdict
from pathlib import Path

from . import config
from .dataset import rows

SYSTEM = "You are shown one photo of a product. Answer the question about the product in the photo."
ANSWER_LINE = {
    "free_text": "Answer in one short sentence.",
    "choice": "Answer in one short sentence.",
    "yes_no": "Start your answer with yes or no.",
    "price": "Reply with only a number, in AED.",
    "rating_1_to_7": "Reply with only one whole number from 1 to 7.",
}
SUBSETS = ("all", "original", "augmented")


def user_prompt(question: dict) -> str:
    """The user message for one question (the image is sent alongside it)."""
    goal = (question["shopper_goal"] or "").strip()
    lead = f'The shopper says: "{goal}". ' if goal else ""
    return f"{lead}{question['question_text'].strip()} {ANSWER_LINE[question['answer_format']]}"


def read_value(answer_format: str, text: str | None):
    """Turn a raw answer into a comparable value: 'yes'/'no', a price, a rating, or the text."""
    text = (text or "").strip()
    if answer_format == "yes_no":
        m = re.match(r"\W*(yes|no)\b", text, re.I)
        return m.group(1).lower() if m else None
    if answer_format == "price":
        m = re.search(r"\d+(?:[.,]\d+)?", text)
        return float(m.group().replace(",", ".")) if m else None
    if answer_format == "rating_1_to_7":
        m = re.search(r"\b([1-7])\b", text)
        return int(m.group(1)) if m else None
    return text or None


def select_images(subset: str, photos: str | None) -> list[dict]:
    """Manifest records to evaluate: filtered by subset and, optionally, by photo key."""
    manifest = json.loads(config.MANIFEST.read_text())
    if photos:
        manifest = [r for r in manifest if r["key"] in photos.split(",")]
    if subset == "original":
        manifest = [r for r in manifest if r["lighting"] == "original"]
    elif subset == "augmented":
        manifest = [r for r in manifest if r["lighting"] != "original"]
    return manifest


def already_answered(out: Path) -> set[tuple]:
    """(photo, lighting, question, repeat) already saved without an error, so a rerun resumes."""
    done = set()
    if out.exists():
        for line in open(out):
            try:
                d = json.loads(line)
            except json.JSONDecodeError:   # a line cut off when a run was stopped
                continue
            if not d["error"]:
                done.add((d["key"], d["lighting"], d["question_id"], d["repeat"]))
    return done


def build_jobs(args) -> list[tuple[dict, dict, int]]:
    """(manifest record, question, repeat) for every answer still to be asked."""
    images = select_images(args.subset, args.photos)
    questions = defaultdict(list)
    for q in rows("questions"):
        questions[q["product_id"]].append(q)
    done = already_answered(args.out)
    jobs = [(r, q, k) for k in range(args.repeats) for r in images for q in questions[r["product"]]
            if (r["key"], r["lighting"], q["question_id"], k) not in done]
    print(f"{len(images)} images, {len(jobs)} answers to ask, {len(done)} already done -> {args.out}", flush=True)
    return jobs


async def run(args) -> None:
    from openai import AsyncOpenAI

    name, revision, port, has_thinking = config.MODELS[args.model]
    client = AsyncOpenAI(base_url=f"http://{args.host}:{port}/v1", api_key="local", timeout=600, max_retries=2)
    # Qwen and Gemma would otherwise think before answering; InternVL has no such switch.
    extra = {"extra_body": {"chat_template_kwargs": {"enable_thinking": False}}} if has_thinking else {}
    jobs = build_jobs(args)
    queue: asyncio.Queue = asyncio.Queue()
    for job in jobs:
        queue.put_nowait(job)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    out = open(args.out, "a")
    images: dict[str, str] = {}   # small cache of base64 images, since one image serves ten questions
    started, count = time.time(), 0

    async def worker():
        nonlocal count
        while not queue.empty():
            record, q, repeat = queue.get_nowait()
            prompt = user_prompt(q)
            path = config.WORK / record["path"]
            if record["path"] not in images:
                if len(images) > 64:
                    images.pop(next(iter(images)))
                images[record["path"]] = base64.b64encode(path.read_bytes()).decode()
            t0, text, finish, usage, error = time.time(), None, None, None, None
            try:
                reply = await client.chat.completions.create(
                    model=name, temperature=0, seed=config.SEED, max_tokens=config.MAX_NEW_TOKENS,
                    messages=[{"role": "system", "content": SYSTEM},
                              {"role": "user", "content": [
                                  {"type": "image_url", "image_url": {"url": "data:image/png;base64," + images[record["path"]]}},
                                  {"type": "text", "text": prompt}]}],
                    **extra)
                text, finish, usage = reply.choices[0].message.content, reply.choices[0].finish_reason, reply.usage
            except Exception as e:   # saved with the error and retried on the next run
                error = repr(e)[:500]
            out.write(json.dumps(dict(
                model=name, revision=revision, key=record["key"], product=record["product"], photo=record["file"],
                lighting=record["lighting"], group=record["group"], distance=record["distance"],
                question_id=q["question_id"], question_type=q["question_type"], answer_format=q["answer_format"],
                repeat=repeat, system=SYSTEM, prompt=prompt, raw=text, value=read_value(q["answer_format"], text),
                prompt_tokens=usage and usage.prompt_tokens, completion_tokens=usage and usage.completion_tokens,
                finish=finish, seconds=round(time.time() - t0, 3), ts=t0, error=error), ensure_ascii=False) + "\n")
            out.flush()
            count += 1
            if count % 1000 == 0:
                print(f"{count} answers, {count / (time.time() - started):.2f}/s", flush=True)

    await asyncio.gather(*[worker() for _ in range(args.concurrency)])
    print(f"finished {count} answers in {time.time() - started:.1f} s")


def main() -> None:
    p = argparse.ArgumentParser(description="Evaluate a served model on the original and/or augmented images.")
    p.add_argument("model", choices=config.MODELS, help="model key (see ambiencebench/config.py)")
    p.add_argument("--subset", choices=SUBSETS, default="all", help="which images to evaluate (default: all)")
    p.add_argument("--run", help="run name, i.e. the output file stem (default: full, original or augmented)")
    p.add_argument("--out", type=Path, help="explicit output file (default: results/responses/<model>/<run>.jsonl)")
    p.add_argument("--photos", help="only these comma-separated photo keys, e.g. milk__normal")
    p.add_argument("--repeats", type=int, default=1, help="ask each image this many times (repeatability run)")
    p.add_argument("--concurrency", type=int, default=32, help="requests in flight")
    p.add_argument("--host", default="127.0.0.1", help="where the vLLM server listens")
    p.add_argument("--dry-run", action="store_true", help="print the first prompts, send nothing")
    args = p.parse_args()
    args.run = args.run or {"all": "full"}.get(args.subset, args.subset)
    args.out = args.out or config.response_file(args.model, args.run)
    if args.dry_run:
        for record, q, k in build_jobs(args)[:12]:
            print(record["key"], record["lighting"], k, "|", user_prompt(q))
        return
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
