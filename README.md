# AygiGen: soil lab report extraction

A grower uploads a soil lab report (PDF or photo). The feature reads it and **proposes** each measurement as a structured value, with a link to where it came from in the report. Lab advice is kept separate from measurements. Reports come from different labs, countries and languages.

> **Status (2026-12-03):** v1 complete: research, output schema, pipeline, eval harness, first measured runs (Claude Haiku 5.5) and the design doc. **Start with [DESIGN.md](DESIGN.md).** Golden labels are pre-filled by a non-LLM parser and awaiting human verification, so the reported numbers are provisional.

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

## Golden labels: generate them from the PDFs

The golden labels are the "right answers" the model is scored against. A plain parser builds them from the PDFs, with no LLM involved. The whole chain is Python and needs no API key:

```bash
uv run python tools/prefill_golden.py --force      # PDFs -> data/golden/<id>/ (CSV sheets, report.json, prefill_log.txt)
uv run python tools/build_golden.py --draft        # sheets -> data/golden/<id>.draft.json (schema + grounding checked)
uv run python -m evals.run score --name haiku55_hybrid --allow-draft   # score a run against them
```

- The output is deterministic: running it again gives byte-identical files.
- `--force` overwrites the sheets, **including any manual verification**. Commit verified sheets first, or leave out `--force` (the script skips existing sheets).
- AGRI produces no draft JSON on purpose. The parser cannot read Cu and B from the misaligned text layer, so they stay empty until a person fills them from the page.

**Draft vs golden.** A `<id>.draft.json` holds what the parser read. Numbers, units, methods and derived links are filled, but lab ratings (bar graphics) and values that exist only on the visible page are missing. It is marked `"verified_by_human": false`, and an eval report scored against it says so in bold. A `<id>.golden.json` is built only after a person has checked every row (next section). It fills the gaps and removes the "provisional" label from the results.

## Check the golden labels yourself

The golden labels (the "right answers" the model is scored against) are pre-filled by a plain parser, **not an LLM**, and must be checked by a person. Anyone, including a reviewer, can repeat that check. Full rules: [`docs/annotation_guideline.md`](docs/annotation_guideline.md).

1. Open the sheets for one report (start with `psu_us`, 14 + 4 rows) next to the PDF:
   - `data/golden/<id>/measurements.csv`, `recommendations.csv`, `report.json`
   - read `data/golden/<id>/prefill_log.txt` first: it lists what the parser could not do
   - compare with the **visible page** (the PDF, or `data/report_images/…/page-N.png`), not with copied PDF text; the text layer can be wrong (AGRI Cu/B)
2. For each row: fix any wrong cell, fill the lab rating from the bar graphic (`rating_label`, `rating_level`, `rating_source=graphic`), and write `y` in the `verified` column. In PyCharm: right-click the CSV → *Edit as Table*.
3. Once **every row of a file has been checked**, you can mark the whole file in one go instead of typing `y` per row:

   ```bash
   uv run python -c "
   import csv,sys; f=sys.argv[1]; r=list(csv.DictReader(open(f,encoding='utf-8')))
   for x in r: x['verified']='y'
   w=csv.DictWriter(open(f,'w',newline='',encoding='utf-8'),fieldnames=r[0].keys()); w.writeheader(); w.writerows(r)
   print(len(r),'rows marked verified in',f)
   " data/golden/psu_us/measurements.csv
   ```

   Run it again with `recommendations.csv`. Only do this after checking. It is a signature, and an unchecked `y` turns a draft into false ground truth.
4. In `report.json`, check the metadata and the `_notes` decisions, then set `"verified": true`.
5. Build the golden file. It refuses unverified rows and validates the schema and grounding:

   ```bash
   uv run python tools/build_golden.py psu_us
   ```

   `OK` writes `data/golden/psu_us.golden.json`. A `WARN` on grounding means the text layer disagrees with the page; that is expected for AGRI Cu/B.
6. Re-score the existing runs against the checked labels. No API calls, free:

   ```bash
   uv run python -m evals.run score --name haiku55_hybrid
   ```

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
| [`results/`](results/) | Run outputs and metrics: [`haiku55_hybrid/report.md`](results/haiku55_hybrid/report.md), [mode comparison](results/comparison.md) |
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
