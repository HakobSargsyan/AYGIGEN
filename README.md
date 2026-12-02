# AygiGen: soil lab report extraction

A grower uploads a soil lab report (PDF or photo). The feature reads it and **proposes** each measurement as a structured value, with a link to where it came from in the report. Lab advice is kept separate from measurements. Reports come from different labs, countries and languages.

> **Status (2026-12-02):** work in progress. Research and output schema are done. Golden labels, pipeline, eval and the design doc are next. Run instructions will be added with the pipeline.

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
| `data/reports/` | The 3 example reports (PDF) |
| `data/report_images/` | Every page rendered to PNG at 200 DPI |

## Reports used

| ID | Report | Source |
|---|---|---|
| `agri_it` | AGRI 2000 Italia, soil analysis, 2022 (1 page, Italian) | Real orchard report, provided with the task |
| `eurofins_nl` | Eurofins Agro (NL), soil sample N4: A6, 2024 (7 pages, English) | Real orchard report, provided with the task |
| `psu_us` | Penn State Agricultural Analytical Services Lab, sample soil test report for tree fruits (2 pages, English) | Public example. Lab site: <https://agsci.psu.edu/aasl> *(direct PDF link to be added)* |

> **Note:** the two orchard reports are real customer documents and contain personal data (names, phone numbers). Keep this repository private.
