"""Steps 7-9: ask every image its product's ten questions through a vLLM server.

One image and one question per request. Every answer is appended as one JSON
line, so a run can be stopped and restarted: answers already saved without an
error are skipped.

    python -m ambiencebench.ask qwen runs/pilot_qwen.jsonl --keys milk__normal   # pilot
    python -m ambiencebench.ask qwen runs/noise_qwen.jsonl --originals --repeats 3  # noise
    python -m ambiencebench.ask qwen runs/full_qwen.jsonl                         # full run
    python -m ambiencebench.ask qwen x.jsonl --dry-run                             # print prompts only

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
from .sheet import rows

SYSTEM = "You are shown one photo of a product. Answer the question about the product in the photo."
ANSWER_LINE = {
    "free_text": "Answer in one short sentence.",
    "choice": "Answer in one short sentence.",
    "yes_no": "Start your answer with yes or no.",
    "price": "Reply with only a number, in AED.",
    "rating_1_to_7": "Reply with only one whole number from 1 to 7.",
}


def user_prompt(question: dict) -> str:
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


def build_jobs(args) -> list[tuple[dict, dict, int]]:
    """(manifest record, question, repeat) for every answer still to be asked."""
    manifest = json.loads(config.MANIFEST.read_text())
    if args.keys:
        manifest = [r for r in manifest if r["key"] in args.keys.split(",")]
    if args.originals:
        manifest = [r for r in manifest if r["lighting"] == "original"]
    questions = defaultdict(list)
    for q in rows("questions"):
        questions[q["product_id"]].append(q)
    done = set()
    if Path(args.out).exists():
        for line in open(args.out):
            try:
                d = json.loads(line)
            except json.JSONDecodeError:   # a line cut off by a stop
                continue
            if not d["error"]:
                done.add((d["key"], d["lighting"], d["question_id"], d["repeat"]))
    jobs = [(r, q, k) for k in range(args.repeats) for r in manifest for q in questions[r["product"]]
            if (r["key"], r["lighting"], q["question_id"], k) not in done]
    print(f"{len(jobs)} to ask; {len(done)} already done", flush=True)
    return jobs


async def run(args) -> None:
    from openai import AsyncOpenAI

    name, revision, port, has_thinking = config.MODELS[args.model]
    client = AsyncOpenAI(base_url=f"http://127.0.0.1:{port}/v1", api_key="local", timeout=600, max_retries=2)
    extra = {"extra_body": {"chat_template_kwargs": {"enable_thinking": False}}} if has_thinking else {}
    jobs = build_jobs(args)
    queue: asyncio.Queue = asyncio.Queue()
    for job in jobs:
        queue.put_nowait(job)
    out = open(args.out, "a")
    images: dict[str, str] = {}   # small cache of base64 images, since one image serves ten questions
    started, count = time.time(), 0

    async def worker():
        nonlocal count
        while not queue.empty():
            record, q, repeat = queue.get_nowait()
            prompt = user_prompt(q)
            if record["path"] not in images:
                if len(images) > 64:
                    images.pop(next(iter(images)))
                images[record["path"]] = base64.b64encode(Path(record["path"]).read_bytes()).decode()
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
            except Exception as e:   # saved and retried on the next run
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
                print(count, round(count / (time.time() - started), 2), "/s", flush=True)

    await asyncio.gather(*[worker() for _ in range(args.concurrency)])
    print(f"finished {count} in {time.time() - started:.1f} s")


def main() -> None:
    p = argparse.ArgumentParser(description="Ask the questions through a running vLLM server.")
    p.add_argument("model", choices=config.MODELS)
    p.add_argument("out", help="JSONL file to append answers to")
    p.add_argument("--keys", help="comma-separated photo keys, e.g. milk__normal (pilot)")
    p.add_argument("--originals", action="store_true", help="only the original light (noise run)")
    p.add_argument("--repeats", type=int, default=1, help="ask each image this many times")
    p.add_argument("--concurrency", type=int, default=32)
    p.add_argument("--dry-run", action="store_true", help="print the jobs and prompts, send nothing")
    args = p.parse_args()
    if args.dry_run:
        jobs = build_jobs(args)
        for record, q, k in jobs[:12]:
            print(record["key"], record["lighting"], k, "|", user_prompt(q))
        return
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
