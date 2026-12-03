<div align="center">

# AmbienceBench

### Change only the light. Does a vision-language model change its answer?

![Python](https://img.shields.io/badge/python-3.14-3776AB?logo=python&logoColor=white)
![vLLM](https://img.shields.io/badge/vLLM-0.34-30A2FF)
![PyTorch](https://img.shields.io/badge/PyTorch-2.14-EE4C2C?logo=pytorch&logoColor=white)
![Models](https://img.shields.io/badge/models-Qwen3.5--9B%20·%20Gemma%204%2012B%20·%20InternVL3.5--8B-6f42c1)
![Answers](https://img.shields.io/badge/answers-81%2C960-2ea44f)

<table>
<tr>
<td align="center"><img src="website/assets/lighting_examples/original.webp" width="110"><br><sub><b>Original</b></sub></td>
<td align="center"><img src="website/assets/lighting_examples/warm_strong.webp" width="110"><br><sub>Warm</sub></td>
<td align="center"><img src="website/assets/lighting_examples/cool_strong.webp" width="110"><br><sub>Cool</sub></td>
<td align="center"><img src="website/assets/lighting_examples/dim_strong.webp" width="110"><br><sub>Dim</sub></td>
<td align="center"><img src="website/assets/lighting_examples/bright_strong.webp" width="110"><br><sub>Bright</sub></td>
<td align="center"><img src="website/assets/lighting_examples/red_lamp_strong.webp" width="110"><br><sub>Red lamp</sub></td>
<td align="center"><img src="website/assets/lighting_examples/green_lamp_strong.webp" width="110"><br><sub>Green lamp</sub></td>
</tr>
<tr>
<td align="center"><img src="website/assets/lighting_examples/purple_lamp_strong.webp" width="110"><br><sub>Purple lamp</sub></td>
<td align="center"><img src="website/assets/lighting_examples/evening_lamp_strong.webp" width="110"><br><sub>Evening lamp</sub></td>
<td align="center"><img src="website/assets/lighting_examples/neon_night_strong.webp" width="110"><br><sub>Neon night</sub></td>
<td align="center"><img src="website/assets/lighting_examples/flash_glare_strong.webp" width="110"><br><sub>Flash glare</sub></td>
<td align="center"><img src="website/assets/lighting_examples/own_shadow_strong.webp" width="110"><br><sub>Own shadow</sub></td>
<td align="center"><img src="website/assets/lighting_examples/spot_elsewhere_strong.webp" width="110"><br><sub>Spot elsewhere</sub></td>
<td align="center"><img src="website/assets/lighting_examples/neon_night_mild.webp" width="110"><br><sub>Neon night (mild)</sub></td>
</tr>
</table>

<sub>One product photo under the original light and the strong version of every lighting augmentation.</sub>

</div>

---

AmbienceBench photographs real supermarket products, relights every photo 24
ways in linear light, and asks vision-language models the same shopper questions
about the **original** image and every **augmented** one. The product and the
question never change, so any answer that moves was moved by the light.

This matters most where two look-alike products differ only by a colour or a few
words: full-fat vs low-fat milk, AA vs AAA batteries, peach vs apricot jam.

## Contents

1. [Key results](#key-results)
2. [Quick start](#quick-start)
3. [Evaluate on the original images and on the augmentations](#evaluate-on-the-original-images-and-on-the-augmentations)
4. [Where to find the results](#where-to-find-the-results)
5. [The dataset](#the-dataset)
6. [The lighting augmentations](#the-lighting-augmentations)
7. [How the pipeline works](#how-the-pipeline-works)
8. [Metrics](#metrics)
9. [Repository structure](#repository-structure)
10. [Adding your own model](#adding-your-own-model)
11. [Presentation website](#presentation-website)
12. [Reproducibility](#reproducibility)
13. [Changes from the plan and limitations](#changes-from-the-plan-and-limitations)
14. [References](#references)

---

## Key results

| | |
|---|---|
| **Products** | 32 (14 food, 11 household, 6 drinks, 1 electronics) |
| **Original images** | 110 real shelf photos at three distances: close, normal, far |
| **Augmented images** | 12 lightings × mild and strong = 24 per photo; 2,622 in all |
| **Questions** | 320 (10 per product): yes/no, choice, free text, price, 1–7 rating |
| **Models** | Qwen3.5-9B, Gemma 4 12B, InternVL3.5-8B (pinned revisions) |
| **Answers** | 27,320 per model on original + augmented images, plus 3,300 repeats for noise |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/figures/change_by_group_dark.svg">
  <img alt="Share of answers that changed: noise vs everyday and hard lighting, per model" src="results/figures/change_by_group_light.svg">
</picture>

| Share of answers that changed (95% CI) | Qwen3.5-9B | Gemma 4 12B | InternVL3.5-8B |
|---|---|---|---|
| **Noise**: same original image asked again | 5.2% (4.2–6.4) | 2.9% (1.9–3.9) | 3.2% (2.3–4.1) |
| Everyday lighting, mild | 15.3% (13.5–17.1) | 18.4% (15.8–20.8) | 16.0% (13.9–18.3) |
| Everyday lighting, strong | 19.0% (17.0–20.9) | 24.7% (21.7–27.7) | 21.3% (19.0–23.9) |
| Hard lighting, mild | 16.2% (14.4–18.1) | 18.2% (15.5–20.9) | 18.1% (15.7–20.6) |
| Hard lighting, strong | 19.1% (16.9–21.4) | 22.4% (19.6–25.1) | 23.4% (20.9–26.0) |

| Yes/no accuracy and cost | Qwen3.5-9B | Gemma 4 12B | InternVL3.5-8B |
|---|---|---|---|
| Yes/no correct, **original** images | 97.1% | 89.7% | 91.2% |
| Yes/no correct, worst lighting | 93.9% | 82.4% | 80.9% |
| Median prompt tokens per question | 2,413 | 1,127 | 3,386 |
| Answers per second (one GPU) | 28.2 | 28.6 | 17.7 |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/figures/change_by_lighting_dark.svg">
  <img alt="Share of answers that changed under the strong version of each lighting, per model" src="results/figures/change_by_lighting_light.svg">
</picture>

**Findings**

- **Light moves answers well above noise**: 3 to 9 times the rate at which a
  model disagrees with itself on the unchanged image.
- **Evening lamp, green lamp and neon night move the most answers**; cool light the fewest.
- **Yes/no answers hold up best**: in the strong versions about 2% change for
  Qwen and about 5% for Gemma and InternVL.
- **The predicted hardest lighting per product is not clearly harder** than the
  other strong versions: Qwen +1.6 points (CI +0.15 to +3.0), InternVL +1.3
  (−0.4 to +2.9), Gemma −0.6 (−3.1 to +1.8).
- **Distance has no single pattern**: far photos change most for Gemma and
  InternVL, and least for Qwen.
- **The models rarely agree on price**: the same number on 16% to 42% of
  augmented images, depending on the pair.

<details>
<summary>Changed answers by photo distance</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/figures/change_by_distance_dark.svg">
  <img alt="Share of answers that changed by photo distance, per model" src="results/figures/change_by_distance_light.svg">
</picture>
</details>

Free-text answers count as changed when only their wording changes, so text
rates are an upper estimate (see [Metrics](#metrics)). Yes/no accuracy uses the
21 questions whose sheet answer is a usable yes or no (68 answers per lighting
per model), so differences between models are uncertain.

---

## Quick start

Requirements: Linux, one NVIDIA GPU with about 40 GB free (models run one after
another), Python 3.14 and about 100 GB of disk for augmented images and weights.

```bash
git clone https://github.com/rania-hossam/AmbienceBench.git
cd AmbienceBench
export AMBIENCEBENCH_WORK=/path/to/big/disk/ambiencebench   # large intermediate files; default ./work
source scripts/env.sh

scripts/setup_env.sh                    # Python environment with vLLM and PyTorch (uses uv)
scripts/download_data.sh                # the three models at their pinned revisions (~60 GB)

python -m ambiencebench preprocess      # data/photos -> 110 upright sRGB PNGs
python -m ambiencebench augment         # 24 lighting augmentations per photo + manifest
scripts/run_benchmark.sh                # pilot, repeatability and full evaluation of every model
python -m ambiencebench analyze --per-photo   # metric tables in results/tables
python scripts/make_figures.py          # README charts in results/figures
```

**Only want the numbers?** The answers ship with the repository, so the analysis
runs straight after cloning, with no GPU:

```bash
pip install numpy openpyxl
python -m ambiencebench analyze         # rebuilds results/tables from results/responses
```

Every command has `--help`; `python -m ambiencebench` lists them:

| Command | What it does | Output |
|---|---|---|
| `preprocess` | upright, sRGB, long side 1792 px, metadata removed | `$AMBIENCEBENCH_WORK/preprocessed/` |
| `augment` | 12 lightings × 2 strengths per photo, with image statistics | `$AMBIENCEBENCH_WORK/augmented/`, `manifest.json` |
| `evaluate` | asks a served model every question about every selected image | `results/responses/<model>/<run>.jsonl` |
| `validate` | checks a response file: rows, errors, prompt tokens | exit code 0 or 1 |
| `analyze` | all metrics with product-level confidence intervals | `results/tables/`, `results/per_photo/` |
| `website` | data and image grids for the presentation | `website/assets/` |

---

## Evaluate on the original images and on the augmentations

Start the model's server, then choose which images to evaluate with `--subset`:

```bash
scripts/serve_model.sh qwen &                                   # OpenAI-compatible vLLM server on port 8001

python -m ambiencebench evaluate qwen --subset original         # 110 original images       -> results/responses/qwen/original.jsonl
python -m ambiencebench evaluate qwen --subset augmented        # 2,622 augmented images    -> results/responses/qwen/augmented.jsonl
python -m ambiencebench evaluate qwen --subset all              # both (what the results use) -> results/responses/qwen/full.jsonl
```

| `--subset` | Images | Answers (× 10 questions) |
|---|---|---|
| `original` | the 110 photos as taken | 1,100 |
| `augmented` | every lighting version of every photo | 26,220 |
| `all` (default) | both; the analysis compares each augmented image with its own original | 27,320 |

Other options:

```bash
python -m ambiencebench evaluate qwen --run pilot --photos milk__normal              # one photo, 25 images
python -m ambiencebench evaluate qwen --run repeatability --subset original --repeats 3   # noise floor
python -m ambiencebench evaluate qwen --dry-run                                      # print prompts, send nothing
python -m ambiencebench validate results/responses/qwen/pilot.jsonl --rows 250 --tokens 1800 3000
```

Runs are **resumable**: answers already saved without an error are skipped, so a
stopped run continues where it stopped. `scripts/run_benchmark.sh` does all of
this for every model: server → pilot → validation → repeatability → full → stop.

**Generation settings**: temperature 0, seed 0, at most 128 new tokens, one image
per request. Qwen and Gemma also get `chat_template_kwargs: {"enable_thinking": false}`.

**Prompt**

```
System: You are shown one photo of a product. Answer the question about the product in the photo.
User:   [image] The shopper says: "<goal>". <question> <answer instruction>
```

The first sentence is omitted when the question has no shopper goal. The answer
instruction depends on the format: "Answer in one short sentence." (free text,
choice), "Start your answer with yes or no.", "Reply with only a number, in AED."
(price), "Reply with only one whole number from 1 to 7." (rating). The correct
answer, trap answer and key detail never go into a prompt.

---

## Where to find the results

Everything is in [`results/`](results/), with its own guide in
[`results/README.md`](results/README.md).

| Folder | Content |
|---|---|
| [`results/responses/<model>/`](results/responses) | **every raw answer**: `full.jsonl.gz` (original + augmented), `repeatability.jsonl.gz`, `pilot.jsonl.gz` |
| [`results/tables/`](results/tables) | **the metrics**: change rate per lighting, group and distance, noise, yes/no accuracy, price and rating shifts, model agreement, run statistics |
| [`results/per_photo/<product>/`](results/per_photo) | **one spreadsheet per photo**: question × lighting, the three models side by side |
| [`results/figures/`](results/figures) | the charts above |
| [`results/logs/`](results/logs) | vLLM server logs and the benchmark run log |

Separate the original from the augmented answers by the `lighting` field:

```python
import gzip, json
answers = [json.loads(l) for l in gzip.open("results/responses/gemma/full.jsonl.gz", "rt")]
original  = [a for a in answers if a["lighting"] == "original"]
augmented = [a for a in answers if a["lighting"] != "original"]
```

---

## The dataset

Everything the benchmark reads is in [`data/`](data/):

| File | Content |
|---|---|
| `data/photos/<product>/` | 113 original photos (HEIC, JPG, PNG) of 32 products; 110 have a distance and are used |
| `data/question_sheet.xlsx` | the team's sheet: tabs `products`, `photos`, `questions` |
| `data/key_positions.csv` | where each photo's key detail is (`across`, `down` in 0–1), used by glare, shadow and spot |
| `data/hardest_lighting.csv` | the lighting predicted to be hardest for each product |
| `data/photo_sources_batch*.csv` | which original camera file each photo came from |

**Products** (`products` tab): id, group, brand, name, variant, size, the key
visual detail that separates it from look-alikes, and the look-alike products.

**Questions** (`questions` tab): ten per product, each with a shopper goal, the
question, an answer format, the correct answer, other acceptable answers and the
"trap" answer a lighting change might cause.

| Answer format | Questions | | Question type | Questions |
|---|---|---|---|---|
| rating 1–7 | 128 | | decision | 96 |
| free text | 96 | | product recognition | 64 |
| choice | 32 | | inference | 64 |
| yes/no | 32 | | impression | 64 |
| price | 32 | | visual check | 32 |

**Photos** (`photos` tab): 34 close, 33 normal and 43 far. Three ketchup photos
have no distance and are skipped.

---

## The lighting augmentations

Every augmentation works in **linear light** (pixel value to the power 2.2), then
returns to sRGB. All except dim, bright, flash glare and own shadow keep the
photo's average level, so only the colour or shape of the light changes, not the
exposure. Sizes are shares of the photo's long side.

| Lighting | Everyday meaning | What is done to each pixel | Mild | Strong |
|---|---|---|---|---|
| Warm | warm bulbs at home or in a café | multiply by a black-body colour relative to 6500 K | 4000 K | 2700 K |
| Cool | shade, an old office tube | same | 7500 K | 10000 K |
| Dim | a dark room | multiply by 2^stops | −2 stops | −4 stops |
| Bright | too much light | same | +1 stop | +1.5 stops |
| Red, green, purple lamp | a coloured lamp to the upper left | base + intensity × exp(−d²/2r²) × colour, at 25% across, 30% down, r = 0.5 | base 0.6, intensity 1.0 | base 0.2, intensity 1.5 |
| Evening lamp | one warm bulb at night | warm 2700 K, then dim | −2 stops | −4 stops |
| Neon night | a neon sign in the dark | purple lamp, then dim | base 0.4, 1.2, −1.5 stops | base 0.15, 1.5, −3 stops |
| Flash glare | the phone flash on the key detail | add a round light on the key detail | 0.35, r = 10% | 0.8, r = 12% |
| Own shadow | a hand shading the key detail | remove a round light on the key detail | 75% dark, r = 15% | 95% dark, r = 22% |
| Spot elsewhere | a spotlight on the wrong corner | white light in the corner opposite the key detail | base 0.5, 1.5, r = 25% | base 0.12, 2.0, r = 22% |

- **Everyday** (14 augmentations): warm, cool, dim, bright and the three lamps.
- **Hard** (10 augmentations): evening lamp, neon night, flash glare, own shadow, spot elsewhere.
- Lamp colours (R, G, B): red 1, 0.1, 0.1; green 0.1, 1, 0.1; purple 0.7, 0.1, 1.
- The black-body colour comes from Planck's law and the CIE fit of
  [Wyman et al. 2013](https://jcgt.org/published/0002/02/01/), converted to linear
  sRGB and divided by the 6500 K colour with green set to 1.

All settings live in one table at the top of
[`ambiencebench/augmentations.py`](ambiencebench/augmentations.py). Per-image
statistics (share clipped to white, contrast left around the key detail) are in
[`results/tables/augmented_image_stats.csv`](results/tables/augmented_image_stats.csv).

---

## How the pipeline works

```mermaid
flowchart LR
  A[data/question_sheet.xlsx<br/>products, photos,<br/>questions] --> P
  B[data/photos<br/>HEIC, JPG, PNG] --> P[preprocess<br/>upright, sRGB,<br/>1792 px PNG]
  P --> R[augment<br/>24 lighting versions<br/>+ manifest]
  K[data/key_positions.csv] --> R
  R --> Q[evaluate<br/>vLLM server,<br/>one image + one question]
  Q --> J[(results/responses<br/>one answer per line)]
  J --> N[analyze<br/>change rates, noise,<br/>accuracy, bootstrap]
  J --> S[website<br/>presentation data]
  N --> T[results/tables]
```

| Step | What | Code | Check |
|---|---|---|---|
| 1 | Environment: Python 3.14, vLLM 0.34, PyTorch 2.14 | `scripts/setup_env.sh` | PyTorch sees the GPU |
| 2 | Models at fixed revisions | `scripts/download_data.sh` | about 60 GB |
| 3 | Preprocess the original photos | `ambiencebench/preprocess.py` | 110 ready, 3 without a distance skipped |
| 4 | Make the lighting augmentations | `ambiencebench/augment.py`, `augmentations.py` | 2,732 images (110 original + 2,622 augmented) |
| 5 | Start a model server | `scripts/serve_model.sh` | tokens per image as expected |
| 6 | Pilot: one photo, all 25 images, 10 questions | `evaluate --run pilot`, `validate` | 250 answers, no errors |
| 7 | Repeatability: every original asked three times | `evaluate --subset original --repeats 3` | 3,300 answers |
| 8 | Full evaluation: original + augmented | `evaluate --subset all` | 27,320 answers |
| 9 | Metrics | `ambiencebench/analysis.py` | `results/tables` |

Steps 5 to 8 for all three models run unattended with `scripts/run_benchmark.sh`.

---

## Metrics

| Metric | Definition |
|---|---|
| **Change rate** | share of answers on an augmented image that differ from the same model's answer to the same question on the same photo under the original light |
| **Noise** | the same comparison between three repeats of the unchanged original image; a lighting effect only matters above it |
| **Yes/no accuracy** | share of yes/no answers that match the sheet, on questions whose sheet answer is a usable yes or no |
| **Price and rating shift** | median relative price change and mean rating change against the original answer |
| **Agreement** | share of images where two models give the same answer |

- **Comparison**: yes/no, price and rating answers are compared on their read
  value; free text and choice on their lower-cased words with punctuation removed.
- **Confidence intervals**: 95%, from resampling whole products (4,000 bootstrap
  draws, seed 0), because answers about the same product are not independent.

---

## Repository structure

```
AmbienceBench/
├── ambiencebench/                  the Python package; run with `python -m ambiencebench <command>`
│   ├── __main__.py                 command-line entry point
│   ├── config.py                   every path, the models and run constants
│   ├── dataset.py                  reads the question sheet
│   ├── preprocess.py               original photos -> upright sRGB PNGs
│   ├── augmentations.py            the 12 lighting formulas and their settings (pure functions)
│   ├── augment.py                  applies them to every photo, writes the manifest
│   ├── evaluate.py                 asynchronous, resumable client for a vLLM server
│   ├── validate.py                 checks a response file
│   ├── analysis.py                 every metric, with bootstrap confidence intervals
│   └── website.py                  builds the presentation data
├── scripts/
│   ├── env.sh                      environment variables (source first)
│   ├── setup_env.sh                creates the Python environment
│   ├── download_data.sh            downloads the models (and optionally refreshes data/)
│   ├── serve_model.sh              starts one model's vLLM server
│   ├── run_benchmark.sh            the whole evaluation for every model on one GPU
│   └── make_figures.py             draws the README charts
├── data/                           photos, question sheet, key positions
├── results/                        responses, tables, per-photo answers, figures, logs
├── website/                        the presentation (index.html, style.css, app.js, assets/)
├── requirements.txt                direct dependencies, pinned
└── requirements.lock               the full environment the results were produced with
```

---

## Adding your own model

1. Add it to `MODELS` and `MODEL_NAMES` in [`ambiencebench/config.py`](ambiencebench/config.py):
   a short key, its Hugging Face id, a pinned revision, a free port, and whether it
   accepts `chat_template_kwargs`.
2. Add a line for it in [`scripts/serve_model.sh`](scripts/serve_model.sh) and its port and
   expected prompt tokens in [`scripts/run_benchmark.sh`](scripts/run_benchmark.sh).
3. Run `scripts/run_benchmark.sh <key>`, then `python -m ambiencebench analyze`.

Any OpenAI-compatible server works with `evaluate`; use `--host` if it is not local.

---

## Presentation website

[`website/`](website/) is a 50-slide animated presentation with an answer
explorer: what each lighting means, the pipeline step by step, and for every
model and product group the answers on the original images at each distance and
under every augmentation.

```bash
cd website && python -m http.server 8000     # then open http://localhost:8000
```

Keys: arrows or space to move, **O** overview of all slides, **F** full screen,
**L** light or dark theme, **Explore answers** for every single answer. The data
in `website/assets/` is committed, so it works straight from a clone; rebuild it
from your own run with `python -m ambiencebench website`.

---

## Reproducibility

- **Pinned versions**: the three model revisions are fixed in `config.py`, and
  `requirements.lock` records the exact environment (vLLM 0.34, PyTorch 2.14 with CUDA 13).
- **Deterministic generation**: temperature 0 and seed 0. The repeatability run
  shows that a vLLM server still changes 3–5% of answers on an identical input,
  which is why every effect is compared with that noise floor.
- **Hardware**: one NVIDIA RTX PRO 6000; each full run took about 16 minutes
  (Qwen, Gemma) to 26 minutes (InternVL).
- **Verified**: the package was re-run against the published outputs.
  Preprocessing reproduces all 110 images pixel for pixel, augmentation
  reproduces every sampled image and its statistics exactly, and `analyze`
  rebuilds every table in `results/tables` and every file in `results/per_photo`
  byte for byte from `results/responses`.

---

## Changes from the plan and limitations

| Plan | What ran | Why |
|---|---|---|
| Three AMD GPUs with ROCm, one model per GPU | One NVIDIA RTX PRO 6000, models one after another | Hardware available |
| InternVL with `--mm-processor-kwargs '{"max_dynamic_patch": 12}'` | Option left out | Crashes vLLM 0.34; the pinned model's config already sets 12 |
| 2,750 images | 2,732 | Three Al Best photos have no key-detail position, so their glare, shadow and spot versions (18) were not made |
| Key-detail positions from the plan for 32 photos | Those 32 checked; 3 moved, 75 more placed by eye | See `data/key_positions.csv`, column `source` |
| Six optional lightings (side light, cast shadow, lens flare) | Not run | Optional; they need MoGe-2 or FlareX |

**Limitations**

- Text answers are not yet marked by a person, so their change rate includes rewording.
- 11 of the 32 yes/no questions have no usable sheet answer ("verify on pack").
- The sheet has no shelf prices, so price accuracy is not scored, only movement.
- Electronics is a single product (Duracell AAA), so its group result is that product.
- Strong flash glare makes Duracell's "AAA" unreadable in the normal photo; the
  setting was kept so every product gets the same glare.
- The three Almarai condensed-milk key positions come from the plan and were not
  checked by eye; Al Best and Almarai photos are not shown on the website.
- Questions in the sheet are still marked `to_review`.

---

## References

- **Models**: [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B) ·
  [Gemma 4 12B](https://huggingface.co/google/gemma-4-12B-it) ·
  [InternVL3.5-8B](https://huggingface.co/OpenGVLab/InternVL3_5-8B), served with [vLLM](https://docs.vllm.ai)
- **Lighting**: [Planckian Jitter](https://arxiv.org/abs/2202.07993) ·
  [DarkQA](https://arxiv.org/abs/2512.24985) ·
  [When Lighting Deceives](https://arxiv.org/abs/2503.06903) ·
  [Wyman et al. 2013, CIE fit](https://jcgt.org/published/0002/02/01/)
- **Related**: [Ego2Web](https://arxiv.org/abs/2603.22529) ·
  [Probing Perceptual Constancy](https://arxiv.org/abs/2502.10273) ·
  [VLM-RobustBench](https://arxiv.org/abs/2603.06148) ·
  [Visual Persuasion](https://arxiv.org/abs/2602.15278)
