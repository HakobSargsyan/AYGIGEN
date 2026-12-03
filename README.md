# AygiGen: soil lab report extraction

A grower uploads a soil lab report (PDF or photo). The feature reads it and **proposes** each measurement as a structured value, with a link to where it came from in the report. Lab advice is kept separate from measurements. Reports come from different labs, countries and languages.

> **Status (2026-12-03):** v1 complete: research, output schema, pipeline, eval harness, measured runs (Claude Haiku 5.5, three input modes, prompt v2) and the design doc. **Start with [DESIGN.md](DESIGN.md).** Golden labels were drafted by Claude Opus 5.5 and checked row by row by a person for all three reports.

## Run it

Requirements: Python ≥ 3.10, [uv](https://docs.astral.sh/uv/), poppler-utils (`pdftotext`, `pdftoppm`, `pdfinfo`), an Anthropic API key.

```bash
uv sync
cp .env.example .env          # then put your ANTHROPIC_API_KEY in .env
```

Extract one report (PDF or photo) → proposals JSON:

```bash
uv run python -m soil_extract "data/reports/sample-soil-test-report-for-tree-fruits.pdf" -o out/psu.json
```

Options: `--mode text|image|hybrid|pdf` (default `hybrid`: page image + its text layer), `--model` (default: the feature model, `claude-haiku-5-5`), `--effort low|medium|high|xhigh|max`.
The output follows [`schema/soil_report.schema.json`](schema/soil_report.schema.json) and includes `review.route` (`auto_ok` / `needs_review` / `rejected`) with the issues found by the deterministic checks.

### Run it on your own report

Any soil lab report works: a digital PDF, a scan or a phone photo (png/jpg/webp), from any lab and in any language.

```bash
uv run python -m soil_extract "path/to/your-report.pdf" -o out/your-report.json
```

The last line on the terminal is a one-line summary: route, number of measurements and recommendations, issues by severity, model, time and cost.

| Report size | Typical time | Typical cost (Haiku 5.5, hybrid) |
|---|---|---|
| 1–4 pages | about 1 minute | about $0.01 |
| 7 pages | about 4 minutes | about $0.05 |

Measured on the three test reports and on two unseen reports (German, Russian).

What to look at in the output JSON:
- `measurements[]`: each value with `value.raw` (as printed) and `value.number`, `unit`, `analyte.code`, `method`, `lab_rating` and `source.page` / `source.text` (where it was found).
- `recommendations[]` and `lab_notes[]`: the lab's advice, kept apart from the measurements.
- `warnings[]`: what the model could not settle (no depth printed, ambiguous date, skipped out-of-scope tests).
- `review.route` and `review.issues[]`: whether a person should check the report, and which values and why.
- `extraction`: model, prompt version, tokens, cost and latency of this run.

Run the whole test set and score it against the golden labels:

```bash
uv run python -m evals.run all --name my_run
```

> **Costs API credit and overwrites.** `all` (and `extract`) calls the model on all three reports: about $0.06 and 4 minutes for hybrid. It writes to `results/<name>/`, so reusing a committed name such as `haiku55_hybrid_v2` replaces the committed results. Use a new `--name`. To re-score the committed runs for free, use `score` (no API calls): `uv run python -m evals.run score --name haiku55_hybrid_v2`.

Add `--mode text` or `--mode image` (with another `--name`) to compare input modes; `--reports eurofins_nl` runs one report. Results go to `results/<name>/`: one output JSON per report, `metrics.json` and a readable `report.md`.
Add `--allow-draft` to score against golden labels that are not yet human-verified (the report then says so).

## Check the research and the schema (Phase 0–1)

These checks need no API key and cost nothing.

1. **Page images (Phase 0).** Every page is already rendered at 200 DPI in `data/report_images/<group>/<report>/page-N.png` (10 pages). To reproduce one report's images:

   ```bash
   mkdir -p /tmp/psu && pdftoppm -r 200 -png "data/reports/sample-soil-test-report-for-tree-fruits.pdf" /tmp/psu/page
   ```

2. **Report survey (Phase 1).** Open [`docs/report_survey.md`](docs/report_survey.md) and go through its section 7 checklist next to the PDFs or the page images. Each item is a claim the schema relies on.
3. **Schema (Phase 1).** Read [`docs/schema.md`](docs/schema.md), then check that the JSON Schema is valid and that the example output passes it:

   ```bash
   uv run python -c "import json,jsonschema; s=json.load(open('schema/soil_report.schema.json')); jsonschema.Draft202012Validator.check_schema(s); e=json.load(open('schema/examples/psu_us.partial.example.json')); errs=list(jsonschema.Draft202012Validator(s).iter_errors(e)); print('schema valid; example errors:', len(errs))"
   ```

   Expected output: `schema valid; example errors: 0`.

## Two models, two roles

| Role | Default | Why |
|---|---|---|
| **Feature model**: reads every uploaded report | `claude-haiku-5-5` | runs on every upload, so it must be cheap and fast |
| **Golden model**: drafts the test-set labels, once per report | `claude-opus-5-5` | runs once, so use the strongest model; must differ from the feature model |

Change either in `.env` (`FEATURE_MODEL=…`, `GOLDEN_MODEL=…`) or with `--model`. A model is never scored against labels it drafted itself: the eval report warns in bold if that happens.

## Golden labels: drafted by an LLM, reviewed by a person

The golden labels are the "right answers" the feature is scored against. One logic for every report, from any lab, with no parser to write:

```bash
uv run python tools/make_golden.py              # GOLDEN_MODEL drafts all reports -> data/golden/<id>/ + <id>.draft.json
uv run python -m evals.run score --name haiku55_hybrid_v2 --allow-draft   # score the feature against the drafts
```

For each report this writes, in `data/golden/<id>/`:
- `model_output.json`, the golden model's raw output
- `measurements.csv`, `recommendations.csv`, `report.json`, the review sheets (one row per value)
- `review_first.txt`, the rows to check first (flagged by the pipeline's own checks)

It also writes `data/golden/<id>.draft.json`, which can be scored right away. The eval report then says the labels are not yet human-verified.

`make_golden.py` never overwrites sheets a person has started verifying (any `y`), unless you pass `--force`.

**Adding a report from a new lab:** put the PDF in `data/reports/`, add one line `"new_lab": "file.pdf"` to `REPORTS` in `tools/golden_format.py`, then run `python tools/make_golden.py new_lab`. No code changes.

**Why a person still reviews.** The golden model and the feature model come from the same family, so they can make the same mistake, and an error both make would count as "correct". The review is what turns a draft into ground truth.

## Check the golden labels yourself

The drafts become ground truth only after a person checks them. Anyone, including a reviewer, can repeat that check. Full rules: [`docs/annotation_guideline.md`](docs/annotation_guideline.md).

1. Open the sheets for one report (start with `psu_us`, 14 + 4 rows) next to the PDF:
   - `data/golden/<id>/measurements.csv`, `recommendations.csv`, `report.json`
   - read `data/golden/<id>/review_first.txt` first: it lists the rows the pipeline's checks flagged
   - compare with the **visible page** (the PDF, or `data/report_images/…/page-N.png`), not with copied PDF text; the text layer can be wrong (AGRI Cu/B). Look for missed values too: compare the page with the sheet row by row
2. For each row: fix any wrong cell, check the lab rating against the bar graphic (`rating_label`, `rating_level`), add missing rows, delete wrong ones, and write `y` in the `verified` column. In PyCharm: right-click the CSV → *Edit as Table*.
3. Once **every row of a file has been checked**, you can mark the whole file in one go instead of typing `y` per row. Do it for **both** sheets of the report, `measurements.csv` **and** `recommendations.csv`:

   ```bash
   uv run python -c "
   import csv,sys; f=sys.argv[1]
   with open(f,encoding='utf-8') as fh: rd=csv.DictReader(fh); cols=rd.fieldnames; r=list(rd)
   if not r: sys.exit(f'{f}: no rows, nothing to verify')
   for x in r: x['verified']='y'
   with open(f,'w',newline='',encoding='utf-8') as fh: w=csv.DictWriter(fh,fieldnames=cols); w.writeheader(); w.writerows(r)
   print(len(r),'rows marked verified in',f)
   " data/golden/psu_us/measurements.csv
   ```

   Then the same command with `data/golden/psu_us/recommendations.csv` at the end. A sheet with no rows (AGRI has no recommendations) needs nothing: the command says so and leaves the file untouched, and `build_golden.py` accepts an empty sheet. The file is only rewritten after it has been read, so an empty sheet keeps its header.

   Only do this after checking. It is a signature, and an unchecked `y` turns a draft into false ground truth.
4. In `report.json`, check the metadata and the `_notes` decisions, then set `"verified": true`.
5. Build the golden file. It refuses unverified rows and validates the schema and grounding:

   ```bash
   uv run python tools/build_golden.py psu_us
   ```

   `OK` writes `data/golden/psu_us.golden.json`. A `WARN` on grounding means the cited text is not in the PDF text layer; check it on the page (expected for AGRI Cu/B, where the text layer is misaligned).
6. Re-score the existing runs against the checked labels. No API calls, free:

   ```bash
   uv run python -m evals.run score --name haiku55_hybrid_v2
   ```

   Repeat for `haiku55_text_v2` and `haiku55_image_v2`. While some reports are still unverified, add `--allow-draft` to score them against their drafts (the report says which).

## How it works

```
file ─► ingest ─► Claude call ─► normalise ─► checks ─► route
        text       schema in        safe unit    schema         auto_ok /
        layer +    the prompt;      conversions  grounding      needs_review /
        page       reply validated, only         vocabulary     rejected
        images     1 repair round                plausibility
                                                 consistency
```

| Path | What |
|---|---|
| `soil_extract/ingest.py` | Detects digital PDF / scan / photo, renders pages, reads the text layer |
| `soil_extract/prompt.py` | System prompt (versioned) and the model-facing schema |
| `soil_extract/llm.py` | The Claude call per input mode; JSON validation and one repair round |
| `soil_extract/normalize.py` | Safe unit conversions (docs/schema.md §5) |
| `soil_extract/checks.py` | Deterministic checks and routing (docs/schema.md §6) |
| `evals/metrics.py` · `evals/run.py` | Matching against golden labels and the metrics |

## What's here

| Path | What |
|---|---|
| [`DESIGN.md`](DESIGN.md) · [html](docs/design.html) | **Design doc**: scope, schema, methods, test set, metrics, thresholds, integration, regression, monitoring |
| [`results/`](results/) | Run outputs and metrics, prompt v2: [`haiku55_hybrid_v2/report.md`](results/haiku55_hybrid_v2/report.md) (default), [`haiku55_text_v2`](results/haiku55_text_v2/report.md), [`haiku55_image_v2`](results/haiku55_image_v2/report.md); [mode comparison](results/comparison.md) · [html](results/comparison.html). Prompt v1 runs are in git history. |
| [`PLAN.md`](PLAN.md) | Working plan by phase (in Armenian) |
| [`AI_WORKFLOW.md`](AI_WORKFLOW.md) | AI tools used and how, logged step by step |
| [`docs/report_survey.md`](docs/report_survey.md) · [html](docs/report_survey.html) | How the 3 example reports differ, and what that means for the schema |
| [`docs/schema.md`](docs/schema.md) · [html](docs/schema.html) | Output schema v1 and the reason for every field |
| [`schema/soil_report.schema.json`](schema/soil_report.schema.json) | Machine-readable JSON Schema |
| [`docs/annotation_guideline.md`](docs/annotation_guideline.md) · [html](docs/annotation_guideline.html) | How golden labels are made and checked |
| `data/golden/<id>/` | Golden-label review sheets (CSV + `report.json`) drafted by the golden model, verified by hand |
| `tools/make_golden.py` | Drafts the golden labels with the golden model, for any report |
| `tools/build_golden.py` | Builds `data/golden/<id>.golden.json` from verified sheets (schema + grounding checks) |
| `results/<run>/` | Pipeline outputs and eval metrics per run |
| `data/reports/` | The 3 example reports (PDF) |
| `data/report_images/` | Every page rendered to PNG at 200 DPI |

## Reports used

| ID | Report | Source |
|---|---|---|
| `agri_it` | AGRI 2000 Italia, soil analysis, 2022 (1 page, Italian) | Real orchard report, provided with the task |
| `eurofins_nl` | Eurofins Agro (NL), soil sample N4: A6, 2024 (7 pages, English) | Real orchard report, provided with the task |
| `psu_us` | Penn State Agricultural Analytical Services Lab, sample soil test report for tree fruits (2 pages, English) | Public example. Lab site: <https://agsci.psu.edu/aasl> *(direct PDF link to be added)* |

> **Note:** the two orchard reports are real customer documents and contain personal data (names, phone numbers). Keep this repository private.
