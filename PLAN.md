# AygiGen — Soil Lab Report Extraction: Work plan

**Sent:** 28.11.2026 · **Deadline:** 03.12.2026, 10:00 · **Effort:** ~3–4 hours
**What matters most:** the design and the reasoning behind decisions (not polished code)

**Schedule:**
- **01.12.** Phases 0–3
- **02.12.** Phases 4–6
- **03.12, morning.** Buffer / final check

---

## The task in short

A grower uploads a soil lab analysis report (PDF or photo). The system:

1. Reads the report (AI/LLM).
2. Proposes each measurement as a **structured value**.
3. The backend **validates and stores** the values.
4. Keeps a **link to the source** (page, text) with every value.
5. Keeps the **lab's advice** separate from the measurements.
6. Works with **different labs, countries and languages**.

**Deliverables:**
1. **Design** (DESIGN.md)
2. **A working first version + measurements** (GitHub repo)
3. **A description of the AI tools workflow**

---

## Phase 0 — Preparation (~15 min)

- [x] Open the 2 attached reports and put them in `data/reports/`
- [x] Download the Penn State AASL tree fruit soil test report sample
- [x] Find 1–2 more public reports **in another language** (DE / ES / RU, etc.); see the list below
- [x] ~~Download the chosen public reports~~ downloaded, but not used in v1 (see the decision below)

### Public reports found (01.12.2026)

| # | Language | What it is | Pages | Why it is useful | Link |
|---|---|---|---|---|---|
| 1 | 🇩🇪 DE | **Bodengesundheitsdienst** (EUF method) sample report, field "Kreuzacker" | 2 | Short and clean. Measurements + **Düngeempfehlung** (advice) on the same page, so good for testing the advice separation. EUF is a different extraction method | https://www.bodengesundheitsdienst.de/wp-content/uploads/2025/05/Gruenland_DE-Muster_mLogo2025.pdf |
| 2 | 🇩🇪 DE | **AGROLAB** Prüfbericht + Düngeempfehlung (EIP Agrar SH project) | 29 | A real commercial lab, long document. Tests provenance (the right page) and several samples | https://www.eip-agrar-sh.de/fileadmin/download/1._Call/Innovation_Kompostsysteme/6_CVII_EIP_Kompost_KAK-Analyse_einer_Bodenprobe_gesamt_u.a.pdf |
| 3 | 🇷🇺 RU | **Moscow State University (МГУ) Analytical Center** sample Протокол испытаний (anonymized) | 4 | Cyrillic, GOST methods, "ст. N из M" format. Ecological (SanPiN) and agrochemical indicators, so the scope must be filtered | https://eco.chem.msu.ru/upload/iblock/bdd/dsml1uk1v4iopdh4dgvijlu93fdl3tmh.pdf |
| 4 | 🇲🇽 ES | **ECOSUR** (Mexico) Informe de resultados, 75 samples | 7 | **Large multi-sample tables**, Olsen P, Spanish. A good stress test for sample_id | https://www.biodiversidad.gob.mx/media/1/region/files/proforco/17-Formato-presentacion-resultados.pdf |
| 5 | 🇺🇸 EN | Penn State AASL. Sample Report and Forms (agronomic) | — | An extra EN example (the tree fruit one must be found on the same site) | https://agsci.psu.edu/aasl/soil-testing/fertility/handbooks/agronomic/forms |

**Decision (02.12).** v1 is built **only on the 3 given reports** (AGRI Italy, Eurofins, Penn State). The 4 extra reports were moved to `data/parked/`, not deleted. DESIGN.md uses them as examples of how to extend the test set.

~~**Suggestion.** For the test set, choose~~ **#1 (DE), #3 (RU), #4 (ES)**. Keep #2 as a "long document" edge case.
**Note.** RU is also realistic for **users near Armenia** (CIS labs, GOST).
- [ ] Make a **photo version** of each (with a phone); optional, for the Phase 5 photo slice
- [x] Create the GitHub repo (private, `HakobSargsyan/AYGIGEN`)
- [x] Start the `AI_WORKFLOW.md` log (fill it in as the work goes, **always in English**)
- [x] Render the PDFs to images → `data/report_images/` (3 reports, 10 pages, 200 DPI)

## Phase 1 — Research and schema (~40 min)

Study all the reports and record how they differ. **AI reads, a person checks.**

- [x] AI survey of the 3 reports → [`docs/report_survey.md`](docs/report_survey.md)
- [x] Human check: the survey's section 7 checklist (7 items) → 7/7 confirmed (02.12)

Findings on the 3 reports (details in section 2 of the survey):

- [x] **Analyte names.** ✅ Different in every report: `Fosforo assim. P` / `P-plant available`, `P-soil stock` / `Phosphate (P2O5)`, `²P`
- [x] **Units.** ✅ ppm, ‰, %, meq/100 g, dS/m / kg/ha, g/ha, mg/kg, µg/kg, mmol+/kg / lb/A. There is also P ↔ P2O5 (element vs. oxide). No `cmol/kg`; `mmol+/kg` is used instead
- [x] **Method.** ✅ P is measured by 4 methods: Olsen (IT), Mehlich-3 (US), CaCl2 and P-AL (NL). The method is written in 3 different places: footer, footnote, on every row
- [x] **Detection limit.** ✅ Only in Eurofins (`Zn < 140 g/ha`). Trap: `<` and `>` also appear in target ranges
- [x] **Lab rating vs. recommendation.** ✅ In all three, ratings are **only graphics**. Advice looks like a measurement row (same nutrient, same unit). AGRI has no advice
- [x] **Several samples.** ❌ None; every report has 1 sample. The schema keeps `samples[]`; this is a gap in the test set. Depth is given only in Eurofins (20–30 cm)

**New findings.** In AGRI's text layer the Cu/B values are on the wrong rows (the image is correct). Values are repeated as both calculated and measured. Penn State's date is ambiguous (MM/DD). `A6` appears in both reports (probably the same block).

### Output schema

- [x] JSON Schema → [`schema/soil_report.schema.json`](schema/soil_report.schema.json), rationale in [`docs/schema.md`](docs/schema.md) (02.12)
- [x] Tested with a partial Penn State example (schema 0 errors, grounding 13/13). This is not a golden label
- v1 defaults were chosen for the open questions (`docs/schema.md` §7); they need to be confirmed with experts

Below is the initial sketch (the final version is in `docs/schema.md`):

| Block | Fields |
|---|---|
| **Report** | lab_name, country, language, report_date, document_type |
| **Samples** | sample_id, field/block name, depth, sampling date |
| **Measurements** | analyte_raw, analyte_code (canonical), value_raw, value (number), qualifier (<, >), unit_raw, unit (canonical), method, sample_id, lab_rating (optional), **source** {page, verbatim text, bbox optional}, confidence |
| **Lab recommendations** | text (original), text_en (translation), category, sample_id, source |
| **Warnings** | unrecognised rows, inconsistencies |

### Out of scope

- AygiGen gives no agronomic advice **of its own**
- Conversion between different extraction methods
- Handwriting, plant tissue and water analyses (detect and reject)
- Automatic storage without human confirmation

## Phase 2 — Test set / ground truth (~40 min)

- [x] ~~Pre-fill with a parser~~ → replaced: **the golden labels are drafted by a second, stronger LLM** (Opus 5.5, `tools/make_golden.py`), while the feature is Haiku 5.5. Both are configured in `.env`. No parser; one logic for every lab
- [x] Converter: `tools/build_golden.py`, which refuses unverified rows and checks the schema and grounding
- [x] **Human check:** compare every row with the page (start with `review_first.txt`), check the ratings and missed rows, set `verified=y` → `build_golden.py`. Done for all three reports (03.12): `data/golden/<id>.golden.json`
- [x] Write the **annotation guideline** → [`docs/annotation_guideline.md`](docs/annotation_guideline.md)
  - what is a measurement, what is advice
  - how to record the source
  - what to do when a value is not readable

**Describe in the design how this would be done in real work:**
- An agronomist defines the list of canonical analytes and the units
- Product decides the scope and the importance of errors (which errors are critical)
- Two annotators, **inter-annotator agreement**, disagreements resolved by an expert
- Stratification by lab, country, language and format (digital PDF, scan, photo)
- Target: 100–200 reports
- Dev and test sets are separate: the prompt is **never tuned** on the test set

## Phase 3 — Building the pipeline (~75 min)

- [x] **Ingest.** Detect the file type. Text layer from a digital PDF; page images from a scan or photo
- [x] **Extraction.** Multimodal LLM + **structured output** (tool use or JSON schema), verbatim source text for every value
- [x] **Normalization.** The model gives the analyte code (closed vocabulary); unit conversion is done by code, **only** in safe cases → `soil_extract/normalize.py`
- [x] **Validation** (backend logic) → `soil_extract/checks.py`:
  - schema validity
  - allowed units for each analyte
  - plausible ranges (e.g. pH between 3 and 10)
  - **Grounding check:** is the verbatim text on the cited page? (a cheap hallucination detector)
- [x] **Routing.** `auto_ok` / `needs_review` / `rejected`. The final confirmation is always a person's
- [x] **CLI.** `report.pdf → proposals.json` → `python -m soil_extract`
- [x] Offline check: golden drafts used as "model output": 0 false alarms, 7/7 deliberate errors caught
- [x] **First real run.** Haiku 5.5, hybrid, $0.06 → `results/haiku55_hybrid/`. Structured-output limit (16 nullable fields) → schema in the prompt + validation + 1 repair round

## Phase 4 — Eval harness and metrics (~40 min)

- [x] A script that runs the pipeline on the test set and compares it with golden → `python -m evals.run all --name <run>` (the scorer was checked with golden against golden and with deliberate errors)
- [x] First numbers against the draft golden labels (provisional)
- [x] Final numbers with verified golden labels (03.12): text, image and hybrid with prompt v2 on all three reports, $0.18 → `results/haiku55_*_v2/`, DESIGN.md §7

| Metric | Why |
|---|---|
| **Hallucination rate** | The most critical: a wrong number can lead to wrong fertilisation |
| **Precision / Recall / F1** (match by analyte + sample) | Whether everything was found and nothing extra was added |
| **Value accuracy** (with a numeric tolerance) | The accuracy of the number |
| **Unit / method accuracy** | A right number with a wrong unit is still wrong |
| **Provenance accuracy** (right page + grounded text) | A requirement of the task |
| **Advice leakage** | Advice must not appear among the measurements |
| **Schema validity, latency, cost/report** | For production |
| **Report-level perfect rate** | % of reports with no error at all |

- [x] Results per report (= lab/language). No photo slice: a gap in the test set (DESIGN.md §7)
- [x] **Baseline:** the same extraction without the checks; what the checks add is the catch / false-alarm rate (DESIGN.md §6)
- [x] **Release thresholds** (proposed) → DESIGN.md §6:
  - hallucination ≤ 0.5%
  - precision ≥ 98%
  - recall ≥ 95%
  - no slice more than 3 points below the target
  - no regression against the previous version

## Phase 5 — Model comparison (~30 min)

- [x] **A.** PDF text → LLM (text only): cannot see the ratings
- [x] **B.** Page image → multimodal LLM
- [x] **C.** Hybrid (image + text): chosen as the default → [`results/comparison.md`](results/comparison.md)
- [ ] Models, large vs. small: only Haiku 5.5 (budget ~$0.17); Sonnet/Opus with the same command and `--model`
- [x] Results table: `results/comparison.md`, DESIGN.md §7
- [x] The choice **with its reasoning** (DESIGN.md §3)
- [x] State honestly: 3 reports is statistically small (DESIGN.md §4, §7)

## Phase 6 — DESIGN.md + README (~45 min)

- [x] 1. Problem and scope / out of scope
- [x] 2. Output schema, with explanations
- [x] 3. Models and methods: what was compared and why this option was chosen
- [x] 4. Test set: how to build it with experts
- [x] 5. Metrics, baseline, thresholds
- [x] 6. Production:
  - **Integration.** Async job (upload → job_id → proposals). The backend re-validates and is the source of truth. The file, model version and prompt version are stored
  - **Regressions.** The eval runs in CI on every PR, with the golden set as a gate
  - **Monitoring.** Validation reject rate, **user edit rate**, latency, cost, drift for new labs and languages
  - **Feedback loop.** User corrections → triage → anonymize → test set (regression case)
- [x] 7. Results (table) and known limitations
- [x] 8. **AI tools.** Which tools and which workflow. What the AI did and what was checked by hand (the golden set was drafted by Opus 5.5 and checked row by row by a person)

---

## Repo structure

- `data/reports/`: input files
- `data/golden/`: the right answers
- `src/`: ingest, extract, normalize, validate
- `eval/`: eval script and results
- `docs/`: annotation guideline
- `DESIGN.md`, `README.md`, `AI_WORKFLOW.md`

---

## Main tips

- **Design matters more than code.** If time runs out, cut code, not DESIGN.md
- **Agronomic understanding.** Method, detection limit, lab rating and advice are different things
- **Grounding check + human-in-the-loop.** The strongest arguments for trustworthiness
- **Log the AI workflow as you go**, not at the end
