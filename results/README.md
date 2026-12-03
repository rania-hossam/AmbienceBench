# Results

Everything the benchmark produced. All of it can be regenerated from
`responses/` with `python -m ambiencebench analyze --per-photo`.

```
results/
├── responses/      every model answer, one JSON line each (the raw evaluation output)
├── tables/         metric tables (CSV), the numbers behind the README
├── per_photo/      one spreadsheet per photo: question × lighting, three models side by side
├── figures/        the README charts (SVG, light and dark)
└── logs/           vLLM server logs and the benchmark run log
```

## Where to look first

| Question | File |
|---|---|
| How often does each model change its answer under each lighting? | [`tables/change_by_lighting.csv`](tables/change_by_lighting.csv) |
| Everyday vs hard lighting, mild vs strong | [`tables/change_by_group.csv`](tables/change_by_group.csv) |
| How much do answers change with no lighting change at all (noise)? | [`tables/noise.csv`](tables/noise.csv) |
| Yes/no accuracy on the original images and under each lighting | [`tables/yesno_accuracy.csv`](tables/yesno_accuracy.csv) |
| What exactly did a model answer for one photo? | `per_photo/<product>/<n>_<distance>__<photo>.csv` |
| Every raw answer with its prompt, tokens and timing | `responses/<model>/full.jsonl.gz` |

## `responses/` — raw model answers

One folder per model (`qwen`, `gemma`, `internvl`), three runs each:

| File | What was evaluated | Answers per model |
|---|---|---|
| `pilot.jsonl.gz` | one photo (`milk__normal`): the original + 24 augmentations × 10 questions | 250 |
| `repeatability.jsonl.gz` | every **original** photo, asked 3 times with nothing changed | 3,300 |
| `full.jsonl.gz` | every **original** photo and every **augmented** image × its product's 10 questions | 27,320 |

Read them with `zcat`, or in Python:

```python
import gzip, json
answers = [json.loads(line) for line in gzip.open("results/responses/qwen/full.jsonl.gz", "rt")]
original  = [a for a in answers if a["lighting"] == "original"]   # the original dataset
augmented = [a for a in answers if a["lighting"] != "original"]   # the lighting augmentations
```

Fields of each line:

| Field | Meaning |
|---|---|
| `model`, `revision` | Hugging Face id and pinned revision |
| `key`, `product`, `photo`, `distance` | which photo (`key` = `<product>__<photo file stem>`) |
| `lighting`, `group` | `original`, or e.g. `neon_night_strong` with group `everyday` / `hard` |
| `question_id`, `question_type`, `answer_format` | which question; format is `yes_no`, `choice`, `free_text`, `price` or `rating_1_to_7` |
| `repeat` | 0, or 0–2 in the repeatability run |
| `system`, `prompt` | the exact messages sent with the image |
| `raw` | the model's answer text |
| `value` | the answer read as a value: `yes`/`no`, a number, a rating, or the text |
| `prompt_tokens`, `completion_tokens`, `finish`, `seconds`, `ts` | cost and timing |
| `error` | the request error, or `null` (there are none in the published runs) |

## `tables/` — metrics

Rates are shares between 0 and 1. `lo` and `hi` are the 95% confidence interval
from resampling whole products (4,000 bootstrap draws, seed 0); `n` is the number
of answers behind the rate.

| File | Columns | Content |
|---|---|---|
| `noise.csv` | model, format, change_rate, lo, hi, n | how often two repeats of the same original image disagree |
| `change_by_lighting.csv` | model, lighting, format, change_rate, lo, hi, n | changed answers per augmentation, vs the same model on the original |
| `change_by_group.csv` | model, group, level, format, … | everyday vs hard, mild vs strong |
| `change_by_distance.csv` | model, distance, format, … | close, normal, far photos |
| `hardest_vs_other_strong.csv` | model, format, hardest, other_strong, diff, lo, hi, products | the predicted hardest lighting per product vs the other strong ones |
| `yesno_accuracy.csv` | model, lighting, accuracy, lo, hi, n | yes/no questions with a usable sheet answer, original and every lighting |
| `yesno_accuracy_by_distance.csv` | model, distance, original_accuracy, lit_accuracy, n_orig | the same, split by distance |
| `price_and_rating_shift.csv` | model, lighting, median_price_change, … | how price and 1–7 rating answers move |
| `agreement_between_models.csv` | format, images, a, b, agree, n | how often two models give the same answer |
| `run_stats.csv` | model, answers, errors, unread, median_prompt_tok, … | size, cost and speed of each full run |
| `augmented_image_stats.csv` | photo_key, lighting, share_clipped_white, key_detail_contrast_rms, … | per image: share of pixels clipped to white and contrast left around the key detail |
| `text_answers_to_mark.csv.gz` | product, question_id, …, answer, times, lightings, mark | every distinct free-text answer once, with a blank `mark` column for a person to grade |

`format` is `all`, one answer format, or `exact_formats` (yes/no, price and rating together).

**When is an answer "changed"?** Yes/no, price and rating answers are compared on
their read `value`. Free-text and choice answers are compared on their lower-cased
words with punctuation removed, so a reworded but equivalent answer counts as a
change. Text change rates are therefore an upper estimate until
`text_answers_to_mark.csv.gz` is marked.

## `per_photo/` — answers side by side

`per_photo/<product>/<n>_<distance>__<photo>.csv` holds one row per question and
lighting (`original` first), with the answer of each model in its own column.
The files are UTF-8 with a byte-order mark, so they open correctly in Excel.

## `logs/`

| File | Content |
|---|---|
| `run_benchmark.log` | the unattended run of all three models (pilot checks, timings) |
| `run_benchmark_internvl_retry.log` | the InternVL rerun after its server option was fixed |
| `vllm_server_<model>.log` | each vLLM server's log during its run |
| `vllm_server_internvl_first_attempt_failed.log` | the crash caused by `max_dynamic_patch` (see the main README) |
| `download_photos.log`, `drive_file_list.txt` | the photo download from the team Drive |
