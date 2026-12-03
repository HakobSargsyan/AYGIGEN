# AI Tools & Workflow Log

This file records which AI tools I used on the AygiGen soil-report exercise, what each one did, and what I checked or decided myself. I update it as the work goes on, not from memory at the end.

## Tools

| Tool | Used for |
|---|---|
| **Claude Code** (desktop app, Claude Opus 5.5) | Task breakdown, planning, reading and surveying the reports, file operations (PDF → image rendering), drafting docs, and later code and evals |
| **poppler-utils** (`pdfinfo`, `pdftotext`, `pdftoppm`) | Page counts, text-layer extraction, and rendering pages to PNG. These are standard CLI tools that Claude Code ran |
| **Claude API** (Claude Haiku 5.5) | The model *inside the product*: the extractor being built and evaluated. Not used to make golden labels |
| **uv**, `jsonschema`, `anthropic` SDK | Python environment, schema validation, API client |

## Working principles

- **AI drafts, I decide.** Claude proposes plans, schemas and code. I review each one before it goes into the repo, and scope decisions are mine.
- **Ground truth is human-made.** The golden test-set labels are filled in and checked **by hand** against the source documents. They are never just LLM output. An eval that grades the model against its own answers proves nothing.
- **AI reads broadly, the human verifies narrowly.** For tasks like surveying reports, Claude reads everything and cites page-level evidence. I then verify a fixed checklist of claims against the PDFs.
- **Log as I go.** Each session adds an entry below.

---

## Log

### 2026-12-01 — Session 1: understanding the task and planning

**1. Task comprehension**
- Pasted the task brief into Claude Code and asked for an explanation in Armenian, my native language, to make sure I understood every requirement.
- Outcome: the deliverables are clear. (1) Design doc, (2) working v1 + measurements in a GitHub repo, (3) this AI-workflow description. Design reasoning matters more than code.

**2. Planning**
- Asked Claude for a step-by-step plan with no code yet. Claude proposed 7 phases (0–6): prep → research & schema → ground truth → pipeline → eval harness → model comparison → design doc.
- Saved the plan as [`PLAN.md`](PLAN.md) with checkboxes and a two-day time split before the 03.12 10:00 deadline.
- Key design ideas from this step that I'm keeping:
  - Extraction method matters (Mehlich-3 P ≠ Olsen P), so the method is a schema field and is never silently converted.
  - **Grounding check:** every extracted value carries a verbatim source snippet, and the backend checks that the snippet exists on the cited page. This is a cheap hallucination detector.
  - Human-in-the-loop: values are *proposed*, never stored without the grower's confirmation.
  - Lab advice is kept in its own `recommendations` block, separate from measurements.

**3. Rendering reports to images**
- Asked Claude to turn each of the 3 example PDFs into page images, since the task says input can be a *photo* and multimodal models take images.
- Claude checked the tools available (`pdftoppm` was installed; ImageMagick and PyMuPDF were not), rendered every page at 200 DPI into `data/report_images/<group>/<report>/page-N.png` (10 pages), checked that page counts match `pdfinfo`, and opened the images to confirm the tables are legible.

### 2026-12-02 — Session 2: report survey (Phase 1, part 1)

**Goal:** design the schema from real data, not assumptions. Before writing any schema, go through the 3 reports and check each item of the Phase 1 checklist (analyte names, units, methods, detection limits, rating vs recommendation, multiple samples).

**What Claude did**
- Read the full text layer of every page (`pdftotext -layout`) and **compared it with the rendered page images**. Claude also checked page 2 of each report, not only the obvious results page.
- Went through the checklist item by item, building a side-by-side table per item across the 3 reports.
- Wrote [`docs/report_survey.md`](docs/report_survey.md): inventory, checklist results with evidence, 8 additional findings, schema implications, open questions for product and domain experts, known test-set gaps, and a human verification checklist.

**Checklist results**
| Item | Result |
|---|---|
| Analyte names differ | ✅ Confirmed. Every report names P, K, OM, pH and CEC differently. Eurofins even has two P concepts (plant-available vs soil stock) |
| Units differ | ✅ Confirmed, and wider than planned: per-mille, per-hectare (kg/ha, g/ha, lb/A), element vs oxide (P vs P2O5), mmol+/kg instead of cmol/kg |
| Method changes the number | ✅ Confirmed. P is measured by **four** methods across three reports (Olsen, Mehlich-3, CaCl2, P-AL), and the method is written in three different places (footer, superscript footnotes, per row) |
| Detection limits (`<`) | ✅ Eurofins only (`Zn < 140 g/ha`, etc.). Trap: `<` / `>` also appear in target ranges |
| Rating vs recommendation | ✅ Confirmed. Ratings exist in **all three reports but only as bar graphics** with no text. Recommendations look like measurement rows (same nutrient, same unit). AGRI has no recommendations at all |
| Multiple samples | ❌ Not in our reports. Each has exactly one sample. The schema keeps `samples[]`, and this is logged as a test-set gap |

**Things the AI found that I would likely have missed in a quick read**
- **The AGRI text layer doesn't match the visible page.** The Cu and B values sit one row above their labels, so a text-only parser can swap them. The text layer also contains a hidden line that is not visible on the page. This is strong evidence for image-based extraction.
- **Derived vs measured duplicates.** Eurofins p.1 values (kg/ha) are *calculated* from the p.7 lab values (mg/kg), as the report says. Penn State shows P both as P2O5 160 lb/A and as P 70 lb/A. The schema needs `value_type: measured | derived` so the eval doesn't count these as duplicates or hallucinations.
- **Numbers in advice text that are not results** (`above about 310 lbs P2O5/acre`), and one measured value hidden in prose (`P-supplying capacity is 15`).
- **Ambiguous date:** Penn State `06/11/2014` is June 11 in the US but reads as 6 November elsewhere.
- **`A6` appears in both orchard reports** (AGRI 2022, Eurofins 2024). It is probably the same orchard block tested twice. This is a product insight (history per field) and a reason to keep `field_id` and `depth` explicit.

- Generated a visual HTML version, [`docs/report_survey.html`](docs/report_survey.html), with page thumbnails, status badges, a side-by-side "text layer vs visible page" example, and a clickable verification checklist. It is easier to review than the Markdown.

**Human check (done):** I verified all 7 checklist items in section 7 of the survey against the PDFs. **7 of 7 confirmed, no wrong claims.** Notes from the check:
- Eurofins depth (`Soil layer: 20 - 30 cm`) is real and visible, but easy to miss. It is not in a results table. It sits in the "Contact & info" block at the bottom of p.6, under the water-volume chart, and the report says the client supplied it. A `20 - 30` on p.1 is a target range, not the depth, so depth must be read from its label.
- Penn State's "footnote ²" is a numbered legend line (`Test Methods: 1:1 soil:water pH, Mehlich 3 (ICP), Mehlich Buffer pH, Summation of Cations`). The small superscript digits on the column headers point to it (²P, ²K, ²Mg, ²Ca → Mehlich 3). The extractor has to resolve this link to get the method.
- Some checklist lines grouped unrelated facts from the same report (e.g. a detection-limit value and the sampling depth), so it took one PDF open per report. That made it quicker but less clear. Future checklists will be one claim per line.

**Scope check before building.** I asked Claude whether the brief requires an upload UI, an API or an agent framework. We reread the brief together. The answer was no: the brief assumes AygiGen already has an agent harness, asks for code with run instructions, and says they will run the feature on a held-out report. Decision: build a CLI (`file → JSON`), a deterministic validator and an eval script. Backend integration, the upload UI and monitoring are described in the design doc, not built. A single extraction call plus deterministic checks is a deliberate choice over a multi-agent setup.

### 2026-12-02 — Session 2 (cont.): output schema (Phase 1, part 2)

**What Claude did**
- Re-read all three reports' text layers and page images, and drafted the schema directly from the survey findings. Each field in [`docs/schema.md`](docs/schema.md) links back to a survey item.
- Wrote [`schema/soil_report.schema.json`](schema/soil_report.schema.json) (JSON Schema 2020-12, strict: `additionalProperties: false`, nullable fields required).
- Hand-wrote a partial Penn State example and validated it: 0 schema errors. A prototype grounding check found all 13 `source.text` snippets on the cited page.
- Caught its own mistake while doing so: the first draft of the example used `...` inside `source.text`, which is not verbatim and would fail grounding. Fixed by citing the real value row.

- Generated a visual HTML version, [`docs/schema.html`](docs/schema.html), with the same styling as the survey page. It adds a block diagram of the output structure (with the "wall" between measurements and advice), one side-by-side "what the lab printed → what we output" example per report, the backend checks as a pipeline, and status badges on the open-question defaults.

**Key design decisions in the draft** *(proposed by Claude; my review: pending)*
- **The model reads, code converts.** The LLM returns raw value + proposed codes. Unit conversion is deterministic code with a whitelist of safe conversions. Per-area ↔ concentration and method ↔ method are never converted.
- **Raw next to code everywhere**, so a reviewer always sees what the lab printed.
- **Measured and derived values are both kept and linked** (`value_type`, `derived_from`), instead of dropping one.
- **No personal-data fields in the schema at all**, so grower names and addresses cannot leak into the output.
- **v1 defaults for the five open questions** (scope, derived vs measured, ratings, depth, field linking), listed in `docs/schema.md` §7 as assumptions to confirm with product and domain experts.

**Repository setup.** Claude initialised git (`main`), added the GitHub remote, and wrote `.gitignore` and a first `README.md`. I commit and push myself. Before writing `.gitignore`, Claude flagged that the two orchard reports are real customer documents with personal data and asked me what to publish. My decision: push them (the repo stays private and is shared only with AygiGen, and the brief asks for the data the results were checked against), but leave the task brief PDF and unused extra files out.

### 2026-12-02 — Session 3: golden labels (Phase 2)

**The problem.** The golden labels are the ground truth for every metric, so they must be human-made. But the 3 reports hold about 150 rows (Eurofins alone: 63 measurements + 34 recommendations), and typing nested JSON by hand is slow and error-prone.

**My decision: pre-fill with a plain parser, then verify every row by hand.** Claude laid out three options (pre-fill + verify, fully manual, manual with reduced scope). I chose pre-fill + verify, with two safeguards:
- **The pre-fill is not an LLM.** `tools/prefill_golden.py` uses regex and table splitting on the PDF text layer. The golden labels never come from the model we will evaluate, so the eval is not circular.
- **Nothing becomes golden without a human.** Every row has a `verified` column. `tools/build_golden.py` refuses to build while any row is unverified, then validates against the schema and runs the grounding check.

**What Claude did**
- Wrote [`docs/annotation_guideline.md`](docs/annotation_guideline.md): what counts as a measurement vs a range vs a recommendation, a column-by-column guide, a rating-scale mapping for the three labs, the 9 known traps from the survey, and how this would scale (two annotators, agreement, expert adjudication).
- Wrote the pre-fill parser, the converter and a flat CSV format (one row per value), which is much easier to check by eye than JSON.
- Ran the pipeline end to end. Strict mode refuses all three reports (nothing verified yet). Draft mode builds Eurofins and Penn State with 0 schema errors and 0 grounding warnings.
- **Honest failures by design:** the parser cannot pair AGRI's Cu and B with their values (text-layer misalignment from the survey), so it leaves them empty and logs "fill from the image". A simulated fix (in a scratch copy) builds fine and produces exactly 2 grounding *warnings* for those rows. The text layer disagrees with the image, so the check flags them for review instead of rejecting them.
- Ratings are bar graphics, so the parser leaves them empty for me.

**Anchoring risk (noted for the design doc).** A pre-filled value looks right even when it is wrong. Mitigations: check against the image, not the PDF text; read `prefill_log.txt` first; the AGRI Cu/B rows are a built-in test the parser cannot pass. At production scale, two independent annotators would catch what one anchored annotator misses.

**Human check:** *(pending)* I verify every row against the page images, fill in ratings and AGRI Cu/B, then build the golden JSON.

**Next:** Phase 3, the extraction pipeline.

### 2026-12-02 — Session 4: pipeline v1 and eval harness (Phases 3–4)

**Scope reminder.** A CLI, not a service: `file → JSON`. One model call plus deterministic code, no agent framework (decided in Session 2).

**What Claude did**
- Checked the current Claude API docs (through Claude Code's API skill) instead of relying on memory: model IDs and prices, structured outputs, which JSON Schema keywords structured outputs accepts, PDF input, and the refusal fallback. Two findings shaped the code: structured outputs does not accept `minLength`, `pattern`, `minimum` and similar keywords, so the model-facing schema is generated from our schema with those stripped and the **full** schema is re-validated afterwards; and every object must be closed and fully required, so pipeline-only fields (`document`, `normalized`, `extraction`, `review`) are removed from what the model sees and filled by code.
- Built `soil_extract/`: ingest (digital PDF vs scan vs photo; page rendering; text layer), prompt (the same 9 rules as the annotation guideline, versioned as `v1`), the model call with four input modes (`text`, `image`, `hybrid`, `pdf`) for the Phase 5 comparison, safe unit normalisation, the five deterministic checks and routing, and the CLI.
- Added a pipeline-filled `review` block (route + issues) and token/mode fields to `extraction` in the schema.
- Built `evals/`: two-stage matching (exact key, then "same analyte and number" so a value found with the wrong unit counts as a unit error, not a miss), and the metrics from the plan, plus two routing metrics: how many wrong predictions the checks send to review (catch rate) and how many correct ones they flag (false alarms).

**How it was tested before any model call** (no API key in the environment yet)
- Golden drafts fed in as if they were model output: 0 false alarms; all 115 snippets grounded.
- Seven deliberate errors injected (invented value, implausible pH, CEC in %, number ≠ printed text, broken `derived_from`, duplicate, bad id): all seven caught and routed to review; a non-soil document was routed to `rejected`.
- The scorer: golden vs itself scores 1.00; five deliberate errors (missed value, hallucinated value, wrong value, wrong unit, advice leaked into measurements) each showed up in the right metric.

**First real run: Claude Haiku 5.5, hybrid mode** (my choice: cheapest model, on a $0.17 budget)
- **First attempt failed with a 400 before any tokens were billed:** structured outputs allows at most 16 nullable/union fields per schema, and ours has 30+ (every field that may be `null` counts). Claude probed the API with tiny requests to find the exact limit instead of guessing. The options were to squeeze the schema (turn `null` into `""` and lose the "not printed" signal) or to give the model the schema in the prompt, validate the reply and allow one repair round. We chose the second; `extraction.repaired` records when the repair ran (it ran once, on Eurofins).
- Cost for all three reports: **$0.06**, 44–205 s per report.
- Scored against the **draft** golden labels (Eurofins, Penn State; AGRI has no golden file until I verify it), so these numbers are provisional:
  - 0 hallucinated values, 0 advice leaked into measurements, every value that was found had the right number, recommendations 34/34 + 4/4.
  - Eurofins: 63/63 values found. Errors: the method code `Em: CCL3` was not mapped to CaCl2 (14 rows), and `expressed_as` was set to the element for 4 cation rows where the report prints none.
  - Penn State: the 4 oxide summary values (P2O5 160 lb/A, …) were marked `measured` instead of `derived`.
  - AGRI: Haiku read Cu 1,1 and B 0,5 correctly from the image, which the text-layer parser could not do. I checked the crop of the page image to confirm.
- **What the checks did not catch:** none of these errors were routed to review (catch rate 0). They are semantic coding errors, not unreadable or invented values, so they need either a lab-method alias table or a stronger model. This is an honest limit of the deterministic checks and goes into the design doc.

**Human check:** *(pending)* verify the golden labels so the numbers stop being provisional.

### 2026-12-03 — Session 5: model comparison and design doc (Phases 5–6)

**Time and budget decision (mine).** With the deadline close and about $0.17 of API credit, I asked Claude to finish Phases 5 and 6 and leave the deeper code review for later. Claude proposed comparing input modes on the two cheap reports (AGRI, Penn State) and keeping Eurofins to the hybrid run, instead of spending the budget on one Opus run.

**What Claude did**
- Ran `text` and `image` modes with Haiku 5.5 next to the existing `hybrid` run ($0.03 for both). Result ([results/comparison.md](results/comparison.md)): text-only reads none of the lab ratings (they are bar graphics); image-only reads them but lost more structure on Penn State; hybrid keeps both at about the same cost, so hybrid is the default and image-only is the fallback for scans and photos.
- Checked the AGRI results by hand against a crop of the page image (Cu, B and the 12 rating bars), because AGRI has no golden file yet.
- Wrote [DESIGN.md](DESIGN.md): scope, schema decisions, methods (including why structured outputs was dropped), test set and expert process, metrics, baseline and release thresholds, provisional results with known limits, integration, regression, monitoring and feedback loop.

**Things I decided or flagged**
- Model comparison across sizes (Sonnet 5.5, Opus 5.5) was not run, because of the budget. The harness supports it with `--model`, and DESIGN.md states the decision rule instead of a result.
- The checks did not catch Haiku's coding errors (catch rate 0). This is written up as a known limit, not hidden.
- Open privacy question: AGRI's `Parcella Prelievo` value may be a person's surname. If it is, it must be removed from the golden labels and `results/`.

**Still open:** human verification of the golden labels. Until then, every number is marked provisional.

## Summary: how AI was used

- **Claude Code** did most of the reading, drafting and coding: the report survey, schema, pipeline, eval harness and docs, plus the first golden pre-fill parser (later replaced by drafts from the golden model, Claude Opus 5.5). It also checked the live Claude API docs instead of relying on memory, and probed the API to find the structured-output limit.
- **I** made the scope and design decisions: no UI or agents, which data to publish, how golden labels are made, the model and budget, and dropping structured outputs. I verified the survey claims against the PDFs (7/7) and own the golden-label verification.
- **Guardrails** kept the AI from grading itself:
  - golden labels are drafted by a different, stronger model (Claude Opus 5.5) than the one being scored (Claude Haiku 5.5), and a person checks every row against the page images (this check is still pending);
  - the eval refuses unverified labels unless explicitly told to use drafts, and then says so in bold;
  - every model output records the model and prompt version.

### 2026-12-03 — Session 6: golden draft for AGRI, and one metric fix

- **My question:** AGRI had no draft golden file because Cu and B were empty, so AGRI was not scored at all. Could preprocessing handle it?
- **What Claude did:** looked at the text layer first. In both rows the value sits *alone* on the line directly above its label. The parser now takes it only in that exact shape, marks the row `CHECK IT ON THE IMAGE`, and the build still raises a grounding warning. The values (Cu 1,1, B 0,5) match the page image. AGRI is now scored: 20/22 values found, value accuracy 1.00; the two misses are the C/N and Mg/K ratios, which the model marked `measured` instead of `derived`.
- **Scoring AGRI exposed a convention mismatch in the metric, not in the model.** The golden labels write `expressed_as: "P"` when the label names the element ("Fosforo assim. P ppm"); the model leaves it null. Both mean element form. Eurofins had the same mismatch the other way round. The metric now treats "the analyte's own element" and null as the same form; only an oxide counts as different. This removed 15 false "unit errors" (11 on AGRI, 4 on Eurofins) and left the real ones.
- Re-scored all runs (no API calls) and updated DESIGN.md, design.html, the comparison and the guideline.

### 2026-12-03 — Session 7: two LLMs, two roles; the parser is gone

**My decision.** The hand-written parser only knew the three v1 layouts, so every new lab would need new parser code. I chose one logic for every report: a strong *golden model* drafts the labels, a cheap *feature model* is what runs and is scored, both configurable, and a person still reviews the drafts. I added API credit for this.

**What Claude did**
- Made the two roles configurable (`FEATURE_MODEL`, default Claude Haiku 5.5; `GOLDEN_MODEL`, default Claude Opus 5.5; set in `.env` or `soil_extract/config.py`).
- Wrote `tools/make_golden.py`. It runs the pipeline with the golden model on any report and writes the same review sheets as before, plus `review_first.txt` (rows the pipeline's checks flagged) and the raw `model_output.json`. It never overwrites sheets a person has started verifying. Adding a lab is now one line in `REPORTS`, with no code.
- Deleted the parser (`tools/prefill_golden.py`); its earlier output stays in git history.
- Added a guard: the golden file records which model drafted it, and the eval report warns in bold if a model is scored against labels it drafted.
- Ran Opus on the three reports: **$1.34**, 0 build errors, 3 grounding warnings (AGRI Cu/B and one Eurofins row, where the text layer differs from the page).

**What the stronger golden labels revealed** (re-scoring Haiku costs nothing)
- Opus read 29 rating bars on Eurofins; **Haiku returned none**. The parser-made labels had no ratings, so this gap was invisible before.
- Opus agrees with the earlier parser labels where they overlap: P2O5 summary values are `derived`, and `Em: CCL3` is CaCl2. So Haiku's coding errors are confirmed by an independent reading, not just by a convention we chose.
- Haiku still gets every number right and invents nothing.

**Why the human review stays:** Opus and Haiku are both Claude and can share a mistake, which the eval would count as correct. The review turns the draft into ground truth.


### 2026-12-03 — Session 8: survey walkthrough and Phase 0–1 checks in the README

- **My request:** go through the report survey line by line in Armenian, then asked whether the README tells a reviewer how to run and check Phase 0–1.
- **What Claude did:** explained every section of `docs/report_survey.md` in Armenian. Found that the README covered the pipeline, eval and golden review, but had no commands for Phase 0–1. Added a "Check the research and the schema (Phase 0–1)" section: how to reproduce the page images with `pdftoppm`, where the survey checklist is, and a one-line JSON Schema check. Ran both commands: 2 pages rendered, `schema valid; example errors: 0`.
- Fixed a wrong cross-reference in the survey ("section 5" → "section 7", the human checklist).

### 2026-12-03 — Session 9: model roles check and annotation guideline as HTML

- **My questions:** which model makes the golden files, and do all docs say the same?
- **What Claude found:** code and the main docs agree: Claude Opus 5.5 drafts the golden labels, Claude Haiku 5.5 is the feature model being scored, and a person verifies. All 136 golden rows are still unverified. Four older lines still describe the deleted parser or claim the golden set is already hand-checked (PLAN.md §8 item, AI_WORKFLOW.md summary, docs/schema.md intro). Not fixed yet; flagged for my decision.
- **My request:** an HTML version of the annotation guideline, like the other docs.
- **What Claude did:** wrote `docs/annotation_guideline.html` from `docs/annotation_guideline.md` (same content, same style as `schema.html`, light and dark mode), and linked it from README.md and DESIGN.md. Checked that it renders and has no horizontal scroll.
- **Follow-up (my decision):** fixed the four outdated lines: PLAN.md §8 now says the golden check is pending; the AI_WORKFLOW.md summary and docs/schema.md now describe Opus drafts plus human review instead of a parser or hand-made labels.

### 2026-12-03 — Session 8 (cont.): Phase 2 walkthrough, and the recorded input mode

- **My request:** walk through Phase 2 (golden labels) and the `tools/` scripts line by line in Armenian; asked where the Claude call is, and what `hybrid` does when there is no image or no text.
- **What Claude explained:** `make_golden.py` has no prompt of its own; it calls the same `soil_extract` pipeline and prompt as the feature, only with the golden model. `hybrid` always has page images (rendered from the PDF); when a scan or photo has no text layer, it falls back to `image`.
- **Bug found and fixed:** after that fallback, `extraction.input_mode` still said `hybrid` (the requested mode, not the one used). `llm.extract` now returns the effective mode and the pipeline records it. Tested without API calls using a fake client: digital PDF + hybrid → `hybrid`; photo + hybrid or text → `image`. The three existing runs are digital PDFs, so their recorded mode was already right.
- **Design doc as HTML:** `docs/design.html` already existed and matches DESIGN.md (all 11 sections, every number present). Only change: its "Related" link now points to `annotation_guideline.html` instead of the `.md`.
- **Mode comparison as HTML:** wrote `results/comparison.html` from `results/comparison.md` (same numbers and text, plus small bar charts), linked it from README.md and DESIGN.md, and pointed design.html to it. Checked it renders with no horizontal scroll.

### 2026-12-03 — Session 10: verified Penn State golden, and a fairer measured/derived metric

- **What I did:** verified the Penn State golden labels by hand and built `psu_us.golden.json`; the first non-provisional score.
- **What the score showed:** recall 0.71 looked bad, but all 4 "missed" and all 4 "invented" rows were the same values (P2O5, K2O, MgO, CaO) with the right numbers, marked `measured` instead of `derived`. Because `value_type` was in both matching keys, one wrong label counted as a miss *and* a false positive, and hid 4 correct ratings.
- **My decision:** count a wrong measured/derived label as a field error, like a wrong unit or pool.
- **What Claude did:** removed `value_type` from the relaxed matching key in `evals/metrics.py`, added `value_type_accuracy`, kept it inside `fully_correct`, and made `derived_found` require the prediction to say `derived`. Checked the scorer: golden vs itself 1.00; a planted label flip, miss, invented value, wrong value, wrong unit and advice leak each land in the right metric. Rescored all three runs for free.
- **Effect:** recall and precision are now 1.00 on every report and mode (every value was found); `fully_correct` is unchanged (the strict metric still counts the label error); Penn State ratings 0/1 → 4/5; method accuracy drops where the newly paired rows have method `calculated` in golden. Updated DESIGN.md §5 and §7, design.html, and comparison.md/html.

### 2026-12-03 — Session 11: prompt v2 (derived values and ratings)

- **My request:** improve the prompt for the errors the eval found.
- **What Claude changed (`soil_extract/prompt.py`, v1 → v2):** general rules, not report-specific ones. value_type is "derived" whenever the lab calculated the number, even if unstated: an oxide printed in addition to a result for the same element (an oxide that is the only form printed stays "measured"), per-area amounts from concentrations, base saturation %, any ratio. Every rated measurement gets its lab rating, pH included, on every page, with a row-by-row check of the rating graphics. The annotation guideline got the same rule, so prompt and golden labels follow one contract. The Eurofins method alias (`Em: CCL3`) was deliberately left out of the prompt: it belongs in a code alias table (DESIGN.md), not in a prompt tuned to the test set.
- **First v2 run (Haiku, hybrid):** AGRI fully correct 0.86 → 0.91, derived found 0 → 1.00; Penn State (verified golden) fully correct 0.71 → 0.93, ratings 4/5 → 5/5, derived found 3/7 → 7/7. Cost ≈ $0.016 for the two. The Eurofins output was lost: the run folder was removed while the run was still writing.
- **One regression, fixed in the prompt:** v2 marked Penn State's CEC (method "Summation of Cations") as derived. CEC by summation is the standard CEC method, so it is "measured" with method `summation_of_cations`; added as an explicit exception in the prompt and the guideline. Not yet re-run.
- **Caveat:** the rules were written after looking at errors on these same 3 reports, so v2's gains here are optimistic. The held-out report is the real test.
- **Full v2 run (all 3 reports, $0.043):** recall/precision 1.00 everywhere; fully correct 0.86 → 0.88; **Eurofins ratings 0/29 → 29/29**; ratings overall 0.60 → 1.00; derived found 0.48 → 1.00; measured/derived 0.87 → 0.99; method 0.80 → 0.93; 0 hallucinations, 0 leakage. Two new errors: Eurofins P-soil stock (mg P2O5/100 g, its own test) marked derived because the oxide rule was too broad; Penn State K/Mg/Ca/acidity lost pool "exchangeable" (printed only in the table header). The CEC exception worked.
- **v3 prompt (written, then set aside):** the oxide rule now applies only when the oxide restates the same test; a table/column header that names the pool counts. Guideline updated to match. One run per prompt on 3 reports cannot separate a prompt effect from run-to-run noise.
- **My decision:** keep prompt v2 and update the docs. The unrun v3 edits were reverted so `prompt.py` matches exactly what produced the v2 results; the two candidate fixes are listed in DESIGN.md §7 and §11 instead. Updated DESIGN.md §3, §7, §11, design.html, comparison.md/html (new "Prompt v1 → v2" section) and README to the v2 numbers.

### 2026-12-03 — Session 12: safe "mark all verified" command

- **What happened:** running the README's one-line "mark the whole sheet verified" command on `data/golden/agri_it/recommendations.csv` (no rows, header only) raised `IndexError` and left the file empty: `open(f, 'w')` truncated it before `r[0]` failed. Claude restored the file from git.
- **Fix in README §"Check the golden labels yourself":** the command now reads the file completely first, stops with a message if there are no rows, and only then rewrites it, so an empty sheet keeps its header. The step now says explicitly to run it for both `measurements.csv` and `recommendations.csv`, and that an empty sheet needs nothing. The re-score step now points to the current run (`haiku55_hybrid_v2`, with `--allow-draft` until every report is verified).

### 2026-12-03 — Session 13: all golden labels verified; clean re-run of every mode

- **What I did:** verified the AGRI and Eurofins golden labels (Penn State was already done), so every number is now final rather than provisional.
- **My request:** delete all old results, re-run everything, report the cost.
- **What Claude did:** deleted the four run folders (v1 runs stay in git history) and re-ran text, image and hybrid with prompt v2 on all three reports. Text mode failed once on Eurofins (invalid JSON even after the repair round); re-running just that report worked. Recorded cost $0.177 (text $0.057, image $0.056, hybrid $0.064); the failed attempt is not in the recorded cost.
- **Results (verified golden):** every mode finds every value (recall/precision 1.00), every number is right, 0 hallucinations, 0 leakage. Hybrid is the only mode with every rating (44/44) and every recommendation (37/37); text reads no ratings (0/44); image misses Penn State's 4 recommendations and 2 ratings. Hybrid fully correct 0.87 fails the 0.95 release gate; the misses are classification (pool from a table header, the `Em: CCL3` method alias, one oxide marked derived). Text-only classified best (0.96), which shows hybrid's pool misses are a prompt issue. Eurofins needed a repair round in every mode.
- **Docs updated:** DESIGN.md (§3 modes, model cost, §7 results now final with a gate check and a mode table, errors, §11 next steps), design.html, comparison.md/html rewritten for the v2 runs, README (status, run commands, links).
- **PLAN.md translated to English** (it was written in Armenian). Same structure, checkboxes and links; content unchanged, so some checkboxes still show the state of 03.12 morning.
- **PLAN.md brought up to date:** the golden human check and the final numbers are marked done, and the AI-tools item no longer says the check is pending.

### 2026-12-03 — Session 14: held-out check and reviewer readiness

- **Held-out check (no changes made):** ran Haiku hybrid on two unseen public reports, German (Bodengesundheitsdienst, EUF, 2 pages) and Russian (MSU Analytical Center protocol, 4 pages), $0.021 total, and checked every value against the pages by hand. All 33 numbers right, 7/7 German ratings right, advice kept separate, no personal data extracted, no crash. Misses were classification and vocabulary: the EUF method not recognised from the title, one German pH marked measured although the lab says it is calculated, GOST methods and `ммоль/100г` not in the vocabulary, hydrolytic acidity and ammonium N skipped (no codes), measurement uncertainty (±) kept only in `raw`. I decided not to change anything for now; files stayed outside the repo.
- **Reviewer readiness:** a clean clone installs and re-scores to the same numbers. README now has "Run it on your own report" (command, typical time and cost, what to read in the output) and a warning that `evals.run all` costs credit and overwrites `results/<name>/`.
