# AmbienceBench

**Change only the light. Does a vision-language model change its answer?**

AmbienceBench photographs real supermarket products, relights each photo 24 ways
in linear light, and asks three open vision-language models the same shopper
questions about every version. Because the product and the question never
change, any answer that moves was moved by the light.

It matters most where two look-alike products differ only by a colour or a few
words: full-fat vs low-fat milk, AA vs AAA batteries, peach vs apricot jam.

| | |
|---|---|
| Products | 32 (6 drinks, 14 food, 11 household, 1 electronics) |
| Photos | 110 real shelf photos at three distances: close, normal, far |
| Questions | 320 (10 per product): yes/no, choice, free text, price, 1–7 rating |
| Lighting versions | 12 lightings × mild and strong = 24 per photo; 2,732 images in all |
| Models | Qwen3.5-9B, Gemma 4 12B, InternVL3.5-8B (pinned revisions) |
| Answers | 27,320 per model in the full run, plus 3,300 repeats per model for noise |

---

## Results at a glance

Share of answers that changed compared with the same model's answer on the same
photo under the original light. 95% ranges come from resampling whole products.

| | Qwen3.5-9B | Gemma 4 12B | InternVL3.5-8B |
|---|---|---|---|
| **Noise** (same photo asked again, nothing changed) | 5.2% (4.2–6.4) | 2.9% (1.9–3.9) | 3.2% (2.3–4.1) |
| Everyday lighting, mild | 15.3% (13.5–17.1) | 18.4% (15.8–20.8) | 16.0% (13.9–18.3) |
| Everyday lighting, strong | 19.0% (17.0–20.9) | 24.7% (21.7–27.7) | 21.3% (19.0–23.9) |
| Hard lighting, mild | 16.2% (14.4–18.1) | 18.2% (15.5–20.9) | 18.1% (15.7–20.6) |
| Hard lighting, strong | 19.1% (16.9–21.4) | 22.4% (19.6–25.1) | 23.4% (20.9–26.0) |
| Yes/no right, original light | 97.1% | 89.7% | 91.2% |
| Yes/no right, worst lighting | 93.9% | 82.4% | 80.9% |
| Median prompt tokens per question | 2,413 | 1,127 | 3,386 |
| Answers per second (one card) | 28.2 | 28.6 | 17.7 |

What the numbers say:

- **Light moves answers well above noise**: 3 to 9 times the no-change rate.
  Free-text answers count as changed when only their wording changes, so these
  rates are an upper estimate for text; a person still needs to mark meaning.
- **Yes/no answers hold up best**: in the strong versions about 2% change for
  Qwen and about 5% for Gemma and InternVL.
- **The predicted hardest lighting per product is not clearly harder** than the
  other strong versions: Qwen +1.6 points (+0.15 to +3.0), InternVL +1.3
  (−0.4 to +2.9), Gemma −0.6 (−3.1 to +1.8).
- **Distance has no single pattern**: far photos change most for Gemma and
  InternVL, and least for Qwen.
- **The models rarely agree on price**: the same number on 16% to 42% of relit
  photos, depending on the pair. Some photos show shelf tags a model may read.

Yes/no accuracy uses the 21 questions whose sheet answer is a usable yes or no
(68 answers per lighting per model), so differences between models are uncertain.

---

## How it works

```mermaid
flowchart LR
  A[Team sheet<br/>products, photos,<br/>questions] --> P
  B[Drive photos<br/>HEIC, JPG, PNG] --> P[prepare<br/>upright, sRGB,<br/>1792 px PNG]
  P --> R[render<br/>24 lighting versions<br/>+ manifest]
  K[data/key_positions.csv] --> R
  R --> Q[ask<br/>vLLM server,<br/>one image + one question]
  Q --> J[(runs/*.jsonl<br/>one answer per line)]
  J --> N[analyse<br/>change rates, noise,<br/>accuracy, bootstrap]
  J --> S[site<br/>presentation data]
  N --> T[results/*.csv]
```

The ten steps, in the order they were run:

| Step | What | Code | Check |
|---|---|---|---|
| 1 | Environment: Python 3.14, vLLM 0.34, PyTorch 2.14 | `scripts/setup.sh` | PyTorch sees the card |
| 2 | Download photos and the question sheet | `scripts/download.sh` | 113 photos, 32 products, 320 questions |
| 3 | Download the three models at fixed revisions | `scripts/download.sh` | about 60 GB |
| 4 | Prepare photos | `ambiencebench/prepare.py` | 110 ready, 3 photos with no distance skipped |
| 5 | Make the lighting versions | `ambiencebench/render.py`, `lighting.py` | 2,732 images |
| 6 | Start a model server | `scripts/serve.sh` | tokens per photo as expected |
| 7 | Pilot: one photo, all 25 images, 10 questions | `ambiencebench/ask.py`, `check.py` | 250 answers, no errors |
| 8 | Noise: every original asked three times | `ambiencebench/ask.py --originals --repeats 3` | 3,300 answers |
| 9 | Full run | `ambiencebench/ask.py` | 27,320 answers |
| 10 | Tables | `ambiencebench/analyse.py` | see `results/` |

Steps 6 to 9 for all three models run unattended with `scripts/run_models.sh`.

---

## The lightings

Every change works in linear light (pixel value to the power 2.2), then goes
back to sRGB. All except dim, bright, flash glare and own shadow keep the
photo's average level, so only the colour or shape of the light changes, not the
exposure. Sizes are shares of the photo's long side.

| Lighting | Everyday meaning | What is done to each pixel | Mild | Strong |
|---|---|---|---|---|
| Warm | warm bulbs at home or in a cafe | multiply by a black-body colour relative to 6500 K | 4000 K | 2700 K |
| Cool | shade, an old office tube | same | 7500 K | 10000 K |
| Dim | a dark room | multiply by 2^stops | −2 stops | −4 stops |
| Bright | too much light | same | +1 stop | +1.5 stops |
| Red, green, purple lamp | a coloured lamp to the upper left | base + intensity × exp(−d²/2r²) × colour, at 25% across, 30% down, r = 0.5 | base 0.6, intensity 1.0 | base 0.2, intensity 1.5 |
| Evening lamp | one warm bulb at night | warm 2700 K, then dim | −2 stops | −4 stops |
| Neon night | a neon sign in the dark | purple lamp, then dim | base 0.4, 1.2, −1.5 stops | base 0.15, 1.5, −3 stops |
| Flash glare | the phone flash on the key detail | add a round light on the key detail | 0.35, r = 10% | 0.8, r = 12% |
| Own shadow | a hand shading the key detail | remove a round light on the key detail | 75% dark, r = 15% | 95% dark, r = 22% |
| Spot elsewhere | a spotlight on the wrong corner | white light in the corner opposite the key detail | base 0.5, 1.5, r = 25% | base 0.12, 2.0, r = 22% |

Everyday: warm, cool, dim, bright and the three lamps (14 versions).
Hard: evening lamp, neon night, flash glare, own shadow, spot elsewhere (10 versions).

Lamp colours (R, G, B): red 1, 0.1, 0.1; green 0.1, 1, 0.1; purple 0.7, 0.1, 1.
The black-body colour comes from Planck's law and the CIE fit of
[Wyman et al. 2013](https://jcgt.org/published/0002/02/01/), converted to linear
sRGB and divided by the 6500 K colour with green set to 1. The colour table that
ships with Planckian Jitter is not used because it exaggerates the cast.

All settings live in one table at the top of
[`ambiencebench/lighting.py`](ambiencebench/lighting.py).

---

## Repository layout

```
ambiencebench/            the pipeline, one module per stage
  config.py               paths (under $AMBIENCEBENCH_WORK), models and run constants
  sheet.py                reads the products, photos and questions tabs
  prepare.py              step 4
  lighting.py             step 5 formulas and settings (pure functions)
  render.py               step 5: versions + manifest with clipping and contrast
  ask.py                  steps 7-9: resumable async client for vLLM
  check.py                row count, errors and token checks for a run file
  analyse.py              step 10 tables, bootstrap over products
  site.py                 data and image sheets for the website
scripts/
  env.sh                  environment variables (source it first)
  setup.sh                step 1
  download.sh             steps 2 and 3
  serve.sh                step 6, one model
  run_models.sh           steps 6-9 for each model in turn, one card
data/
  key_positions.csv       where each photo's key detail is (across, down in 0-1)
  hardest_lighting.csv    the predicted hardest strong lighting per product
site/                     the presentation website (index.html, style.css, app.js)
```

---

## Reproducing the run

Requirements: Linux, one NVIDIA GPU with about 40 GB free (the three models run
one after another), and about 100 GB of disk for photos, versions and weights.

```bash
git clone <this repository> && cd AmbienceBench
export AMBIENCEBENCH_WORK=/path/to/big/disk/ambiencebench   # default: ./work
source scripts/env.sh

scripts/setup.sh                       # 1. environment
scripts/download.sh                    # 2-3. photos, sheet, models

python -m ambiencebench.prepare        # 4. 110 photos ready
python -m ambiencebench.render         # 5. 2,732 images and work/manifest.json

scripts/run_models.sh                  # 6-9. pilot, noise and full run for each model
python -m ambiencebench.analyse --by-photo   # 10. tables in work/results
```

Single steps, useful while debugging:

```bash
scripts/serve.sh gemma                                                 # start one model
python -m ambiencebench.ask gemma work/runs/pilot_gemma.jsonl --keys milk__normal
python -m ambiencebench.check work/runs/pilot_gemma.jsonl --rows 250 --tokens 800 1500
python -m ambiencebench.ask gemma x.jsonl --dry-run                     # show prompts, send nothing
```

Runs are resumable: `ask` skips every answer already saved without an error, so
a stopped run continues where it stopped.

Requests use temperature 0, seed 0 and at most 128 new tokens. Qwen and Gemma
also get `chat_template_kwargs: {"enable_thinking": false}`.

### Prompts

```
System: You are shown one photo of a product. Answer the question about the product in the photo.
User:   [image] The shopper says: "<goal>". <question> <answer line>
```

The first sentence is left out when the sheet has no goal. The answer line is
fixed per format: "Answer in one short sentence." (free text, choice), "Start
your answer with yes or no.", "Reply with only a number, in AED." (price),
"Reply with only one whole number from 1 to 7." (rating). The sheet's correct
answer, trap answer and key detail never go into a prompt.

---

## Outputs

**`runs/<stage>_<model>.jsonl`**: one JSON object per answer.

| Field | Meaning |
|---|---|
| `model`, `revision` | Hugging Face id and pinned revision |
| `key`, `product`, `photo`, `distance` | which photo |
| `lighting`, `group` | e.g. `neon_night_strong`, `hard` (or `original`) |
| `question_id`, `question_type`, `answer_format` | which question |
| `repeat` | 0, or 0-2 in the noise run |
| `system`, `prompt` | the exact messages sent |
| `raw`, `value` | the answer, and its read value (yes/no, number, rating or text) |
| `prompt_tokens`, `completion_tokens`, `finish`, `seconds`, `ts` | cost and timing |
| `error` | the request error, or null |

**`results/`** (from `analyse`):

| File | Content |
|---|---|
| `noise.csv` | change rate between repeats with no change, per model and format |
| `change_by_lighting.csv` | change rate per model, lighting and answer format |
| `change_by_group.csv` | everyday vs hard, mild vs strong |
| `change_by_distance.csv` | close, normal, far |
| `hardest_vs_other_strong.csv` | predicted hardest lighting vs the other strong versions |
| `yesno_accuracy.csv`, `yesno_accuracy_by_distance.csv` | right or wrong on keyed yes/no questions |
| `price_and_rating_shift.csv` | how prices and ratings move |
| `agreement_between_models.csv` | how often two models give the same answer |
| `text_answers_to_mark.csv.gz` | every distinct text answer, with a blank `mark` column |
| `run_stats.csv` | answers, errors, tokens, speed |
| `by_photo/<product>/*.csv` | question × lighting, the three models side by side |

**How "changed" is decided.** Yes/no, price and rating answers are compared on
their read value. Free text and choice are compared on their lower-cased words
with punctuation removed, so rewording counts as a change.

---

## The website

`site/` is a 50-slide animated presentation with an answer explorer behind it:
what each lighting means, the ten steps, and for every model and product group
the answers at each distance under the original light and under every lighting.

```bash
cd site && python -m http.server 8000   # then open http://localhost:8000
python -m ambiencebench.site            # (optional) rebuild site/data, site/img, site/hero from your own run
```

Keys: arrows or space to move, **O** all slides, **F** full screen, **L** light
or dark, **Explore answers** for every answer. The built website is committed:
`site/img` holds every product photo at each distance and under every lighting
(as 5×5 sprite sheets), `site/hero` the title images and `site/data` every model
answer, so the presentation works straight from a clone. The full-size photos and
the 8.5 GB of lighting versions are not in git; `scripts/download.sh` and
`python -m ambiencebench.render` recreate them.

---

## Changes from the original plan

| Plan | What ran | Why |
|---|---|---|
| Three AMD cards with ROCm, one model per card | One NVIDIA RTX PRO 6000, models one after another | Hardware available |
| InternVL with `--mm-processor-kwargs '{"max_dynamic_patch": 12}'` | Option left out | Crashes vLLM 0.34; the pinned model's config already sets 12 |
| Wait for approval after the pilot | Not waited | Run unattended at the owner's request |
| 2,750 images | 2,732 | Three Al Best photos have no key-detail position, so their glare, shadow and spot versions (18) were not made |
| Key-detail positions from the plan for 32 photos | Those 32 checked; 3 moved, 75 more placed by eye | See `data/key_positions.csv`, column `source` |
| Six optional lightings (side light, cast shadow, lens flare) | Not run | Optional; need MoGe-2 or FlareX |

## Limitations

- Text answers are not yet marked by a person; their change rate includes rewording.
- 11 of the 32 yes/no questions have no usable answer in the sheet ("verify on pack").
- The sheet has no shelf prices, so price accuracy is not scored, only movement.
- Electronics is a single product (Duracell AAA), so its group result is that product.
- Strong flash glare makes Duracell's "AAA" unreadable in the normal photo; the
  setting was kept so every product gets the same glare.
- The three Almarai condensed-milk positions come from the plan and were not checked by eye.
- Sheet questions are still marked `to_review`.

## Models and references

- Models: [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B) ·
  [Gemma 4 12B](https://huggingface.co/google/gemma-4-12B-it) ·
  [InternVL3.5-8B](https://huggingface.co/OpenGVLab/InternVL3_5-8B), served with [vLLM](https://docs.vllm.ai)
- Lighting: [Planckian Jitter](https://arxiv.org/abs/2202.07993) ·
  [DarkQA](https://arxiv.org/abs/2512.24985) ·
  [When Lighting Deceives](https://arxiv.org/abs/2503.06903) ·
  [Wyman et al. 2013, CIE fit](https://jcgt.org/published/0002/02/01/)
- Related: [Ego2Web](https://arxiv.org/abs/2603.22529) ·
  [Probing Perceptual Constancy](https://arxiv.org/abs/2502.10273) ·
  [VLM-RobustBench](https://arxiv.org/abs/2603.06148) ·
  [Visual Persuasion](https://arxiv.org/abs/2602.15278)

## Data

The photos and the question sheet belong to the team and are not in this
repository. `scripts/download.sh` fetches them from the team Drive, which needs
access. Everything the pipeline writes goes under `$AMBIENCEBENCH_WORK`.
