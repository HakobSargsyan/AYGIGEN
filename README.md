# AygiGen: soil lab report extraction

A grower uploads a soil lab report (PDF or photo). The feature reads it and **proposes** each measurement as a structured value, with a link to where it came from in the report. Lab advice is kept separate from measurements. Reports come from different labs, countries and languages.

> **Status (2026-12-02):** work in progress. Research, output schema, pipeline (v1) and eval harness are built. Golden labels are pre-filled and awaiting human verification; first real model runs and the design doc are next.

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

Options: `--mode text|image|hybrid|pdf` (default `hybrid`: page image + its text layer), `--model` (default `claude-opus-5-5`), `--effort low|medium|high|xhigh|max`.
The output follows [`schema/soil_report.schema.json`](schema/soil_report.schema.json) and includes `review.route` (`auto_ok` / `needs_review` / `rejected`) with the issues found by the deterministic checks.

Run the whole test set and score it against the golden labels:

```bash
uv run python -m evals.run all --name opus55_hybrid
```

Results go to `results/<name>/`: one output JSON per report, `metrics.json` and a readable `report.md`.
Add `--allow-draft` to score against golden labels that are not yet human-verified (the report then says so).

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

## What's here so far

| Path | What |
|---|---|
| [`PLAN.md`](PLAN.md) | Working plan by phase (in Armenian) |
| [`AI_WORKFLOW.md`](AI_WORKFLOW.md) | AI tools used and how, logged step by step |
| [`docs/report_survey.md`](docs/report_survey.md) · [html](docs/report_survey.html) | How the 3 example reports differ, and what that means for the schema |
| [`docs/schema.md`](docs/schema.md) · [html](docs/schema.html) | Output schema v1 and the reason for every field |
| [`schema/soil_report.schema.json`](schema/soil_report.schema.json) | Machine-readable JSON Schema |
| [`docs/annotation_guideline.md`](docs/annotation_guideline.md) | How golden labels are made and checked |
| `data/golden/<id>/` | Golden-label annotation sheets (CSV + `report.json`), verified by hand |
| `tools/prefill_golden.py` | Pre-fills the annotation sheets from the PDF text layer (plain parser, no LLM) |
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
