# Design: soil lab report → measurement proposals

**Feature.** A grower uploads a soil lab report (PDF or photo). The system proposes each measurement as a structured value with a link to where it came from, keeps the lab's advice separate, and works across labs, countries and languages. The grower confirms before anything is stored.

**What exists in this repo (v1).** A CLI (`file → JSON`), deterministic checks and routing, golden labels for the 3 example reports (drafted by a second, stronger LLM, then checked row by row by a person), an eval harness, and first measured runs. The backend integration, UI and monitoring are designed here, not built. AygiGen already has an agent harness, so v1 is a single well-tested capability that harness can call.

Visual version: [docs/design.html](docs/design.html). Related documents: [report survey](docs/report_survey.md) · [output schema and rationale](docs/schema.md) · [annotation guideline](docs/annotation_guideline.md) ([html](docs/annotation_guideline.html)) · [eval results](results/haiku55_hybrid_v2/report.md) · [mode comparison](results/comparison.md) · [AI workflow](AI_WORKFLOW.md).

---

## 1. Problem and scope

The three example reports already show the real difficulty (details in the [survey](docs/report_survey.md)):

- **Same nutrient, different meaning.** Phosphorus is measured by four methods across three reports (Olsen, Mehlich-3, CaCl2, P-AL). The numbers are not comparable, and the method is printed in three different places: a footer, a superscript legend, or per row.
- **Units and forms.** ppm, ‰, mmol+/kg, kg/ha, g/ha, lb/A. Element vs oxide (P vs P2O5, ×2.29). Per-area values computed from concentrations.
- **Advice looks like data.** "Potassium (K2O) 230 kg/ha" on Eurofins p.2 is a recommendation, printed in the same shape as a result.
- **Ratings are graphics.** All three labs show their rating only as a bar.
- **The text layer lies.** On AGRI, Cu and B sit one row away from their labels in the PDF text, and there is a hidden line that is not visible on the page.
- **Traps.** Detection limits (`< 140`), target ranges printed beside results (`20 - 30` next to a value is a range, not the depth), ambiguous dates (`06/11/2014`), and a field name (`A6-45cm`) that exists only in the file name.

**In scope (v1).** Chemical and basic physical measurements (texture, bulk density) with method, unit, chemical form, detection-limit qualifier, reference range, lab rating and provenance. Lab numeric recommendations and text notes, kept separate. Report metadata (lab, country, language, dates, sample, depth). Digital PDFs, scanned PDFs and photos.

**Out of scope (v1).** Our own agronomic ratings or advice. Conversions between extraction methods or between per-area and concentration. Soil biology and structure scores (skipped with a warning). Plant tissue, water and manure reports (rejected). Handwriting (flagged, routed to review). Personal data: the schema has no field for it.

## 2. Output schema

Full definition: [`schema/soil_report.schema.json`](schema/soil_report.schema.json); rationale per field: [`docs/schema.md`](docs/schema.md); the visual version: [`docs/schema.html`](docs/schema.html).

Key decisions:

1. **Proposals, not facts.** Every value goes to the grower for confirmation.
2. **Raw next to code.** `analyte.raw` "Fosforo assim. P" sits next to `analyte.code` "p". A reviewer always sees what the lab printed; a wrong code can be fixed without losing the original.
3. **The model reads; code converts.** The model copies values. Unit conversion is deterministic code with a whitelist (ppm → mg/kg, ‰ → %, meq/100g → cmol(+)/kg, oxide → element). Never across methods, never per-area ↔ concentration.
4. **Meaning = analyte + method + pool + chemical form.** `(p, olsen, available, P)` and `(p, mehlich3, -, P2O5)` are different things and stay different.
5. **Measured vs derived.** Values the lab calculated (kg/ha from mg/kg, P2O5 from P, saturation % from cations) are kept, marked `derived`, and linked to their source with `derived_from`. Nothing is silently dropped and nothing is double-counted.
6. **Provenance on every value.** `source = {page, verbatim visible text}`. The method has its own source, because it is often printed elsewhere.
7. **Measurements and advice never mix.** `measurements[]` vs `recommendations[]` and `lab_notes[]`.
8. **Nothing assumed.** Missing method, depth or rating is `null` plus a warning, never a typical value.
9. **Pipeline fields** `normalized`, `extraction` (model, prompt version, tokens, cost, latency) and `review` (route + issues) are filled by code, never by the model.

## 3. Models and methods

```
file ─► ingest ─► Claude call ─► normalise ─► checks ─► route ─► grower confirms
```

| Step | What | Why |
|---|---|---|
| Ingest (`soil_extract/ingest.py`) | Detect digital PDF / scan / photo; render pages; read the text layer | The text layer helps read digits and powers the grounding check; images are needed for ratings and photos |
| Extraction (`llm.py`, `prompt.py`) | One multimodal call. The schema and the 9 extraction rules are in the system prompt. The JSON is validated; an invalid reply gets one repair round with the exact errors | One call is cheaper, faster and easier to test than an agent loop. The rules are the same ones the annotators follow |
| Normalise (`normalize.py`) | Safe unit conversions only | LLM arithmetic is unreliable and unverifiable |
| Checks (`checks.py`) | Schema, grounding, vocabulary, plausibility, consistency | Cheap, deterministic, explainable |
| Route | `auto_ok` / `needs_review` / `rejected`, with per-item issues | Tells the UI what to highlight |

**Why not structured outputs.** We first used the API's structured outputs to enforce the schema. It refused the schema: at most 16 nullable/union fields, and ours has 30+ (every "may be null" field counts). Squeezing the schema under the limit would have removed the nulls that mean "not printed". So the schema goes into the prompt and the reply is validated afterwards, with one repair round. The full schema is still the contract: the final output is always validated against it.

**Grounding check (the hallucination detector).** After whitespace normalisation, `source.text` must appear on the cited page and `value.raw` must appear inside it. A snippet that is not verbatim, but whose words and value are all on the page (AGRI's misaligned text layer), is a weak match and goes to review instead of being rejected. Scans and photos have no text layer, so grounding needs an OCR step there. That is not built in v1; those documents are reported as "grounding not checked".

**Input modes compared** ([results/comparison.md](results/comparison.md) · [html](results/comparison.html)). On the same model and prompt:
- `text` cannot see any rating (0 of 44), because every lab prints ratings as bars, and it returned broken JSON on the 7-page Eurofins report once (a retry worked). It classifies well (fully correct 0.96).
- `image` reads most ratings but missed 2 of Penn State's 5 and all 4 of its recommendations.
- `hybrid` (each page image + its text layer) got every rating (44 of 44) and every recommendation, at about the same cost.

**Decision: hybrid for digital PDFs, image-only when there is no text layer.**

**Model choice: two roles.** The *feature model* reads every upload, so it must be cheap: **Claude Haiku 5.5** ($0.06 for the three reports, hybrid). The *golden model* drafts the test-set labels once per report, so it should be the strongest available: **Claude Opus 5.5** ($1.34 once). Both are set in `soil_extract/config.py` or `.env`, and must differ. Against the human-verified labels, Haiku (prompt v2) gets every number and every lab rating right and invents nothing; what remains are classification errors (pool, method; §7). The rule for the feature model: the cheapest that passes the release thresholds (§6) on the human-reviewed set. Next candidate if Haiku fails after the prompt and alias fixes: Sonnet 5.5.

## 4. Test set and experts

**Now (v1).** The 3 reports, with golden labels made in a way that keeps the eval honest:
1. **Two LLMs, two roles** (both configurable in `soil_extract/config.py` / `.env`). The *golden model* (Claude Opus 5.5, the strongest) drafts the labels once per report with `tools/make_golden.py`. The *feature model* (Claude Haiku 5.5, cheap) is what runs in production and what the eval scores. A model is never scored against labels it drafted: the eval warns in bold if it is. One logic for every report, from any lab: no parser per layout.
2. A person checks every row against the **page image** (not the PDF text) and marks it `verified`. `tools/build_golden.py` refuses to build until every row is verified, then validates the schema and grounding.
3. The rules annotators follow ([guideline](docs/annotation_guideline.md)) are the same 9 rules the model follows. Otherwise the eval would measure disagreement about conventions.

Why the person matters: the two models come from the same family and can share a mistake, which the eval would then count as correct. The risk in the review is anchoring: a drafted value looks right. Mitigations: check against the page, start with the rows the pipeline's checks flagged (`review_first.txt`), and look for missing rows, not only wrong ones. A drafting model from another vendor would make shared mistakes rarer still.

**Building it out with domain experts.**
- **Sampling.** Stratify by lab, country/language, format (digital / scan / phone photo) and layout family. Aim for at least 10 reports per stratum that matters commercially. Include the gaps we know about: multi-sample reports (none of the 3 has more than one sample), photos, scans, handwritten notes, non-Latin scripts, and non-soil documents (which should be rejected).
- **Photos.** For existing PDFs, a phone photo of the printout gives a paired photo slice with the same golden labels.
- **Labelling.** Two annotators label each report independently. Disagreements go to an agronomist, who decides and updates the guideline. Track agreement per field: method and rating are where we expect disagreement.
- **Experts decide the open questions** (`docs/schema.md` §7): scope beyond chemistry, whether derived values are shown, rating scale mapping, whether depth is required, and field linking.
- **Privacy.** Real reports contain grower names and phone numbers. Golden files store no personal fields. Report files stay in private storage with access control; for sharing, the PII is redacted from the page images.

## 5. Metrics

Computed by `evals/metrics.py` against the golden labels. Measurements are matched per sample on `(analyte, pool, unit, chemical form, measured/derived)`. A second pass matches "same analyte, same number", so a value found with a wrong unit, pool or measured/derived label counts as a field error, not as a miss plus an invented value. `expressed_as` is compared by chemical form: naming the analyte's own element ("P" for phosphorus) and leaving it null both mean element form and count as equal; only an oxide (P2O5, K2O, ...) is a different form.

| Metric | Why it matters |
|---|---|
| **Hallucination rate** (predicted values that match nothing and are not printed anywhere) | A wrong number can cause wrong fertilisation. The most important metric |
| **Precision / recall** | Nothing invented, nothing missed |
| **Fully correct** (value + unit + form + pool + measured/derived right) | A right number with the wrong unit is still wrong |
| Value / unit / method / pool / measured-derived accuracy | Pinpoints *which* field fails |
| **Advice leakage** | A recommendation stored as a measurement misinforms the grower |
| Provenance (page) accuracy | The "link to where it came from" requirement |
| Rating and reference-range accuracy | Fields the grower sees next to the value |
| Recommendation precision / recall | Lab advice kept, and kept separate |
| **Review catch rate / false-alarm rate** | Do the checks send wrong values to review, and how many right ones do they bother the grower with? |
| Report-level fields, cost, latency, repair rate | Product and operations |

Results are reported overall and per slice (lab, language, format), never only as an average.

## 6. Baseline and release thresholds

**Baseline.** The baseline is the same model with the raw extraction and no checks. The extraction metrics are identical, because the checks do not change values. What the checks add is measured separately: the catch rate and false-alarm rate. Showing both makes clear how much the deterministic layer contributes, and where it contributes nothing (§7).

**Proposed thresholds to ship** (on the verified test set, per slice):

| Gate | Threshold |
|---|---|
| Hallucination rate | ≤ 0.5 % of values |
| Precision | ≥ 98 % |
| Recall | ≥ 95 % |
| Fully correct | ≥ 95 % |
| Advice leakage | 0 |
| Any slice | not more than 3 points below the overall number |
| Regression | no metric worse than the previous release beyond noise |

**Why these levels.** Every value is confirmed by the grower. Recall misses cost the grower typing, while hallucinations risk a wrong decision, so the hallucination gate is the strictest.

## 7. Results

Feature model Claude Haiku 5.5 (hybrid mode, prompt v2), scored against golden labels drafted by Claude Opus 5.5 and **checked row by row by a person for all three reports**. Full report: [results/haiku55_hybrid_v2/report.md](results/haiku55_hybrid_v2/report.md).

| | Eurofins (NL, 7 p.) | Penn State (US, 2 p.) | AGRI (IT, 1 p.) |
|---|---|---|---|
| Values found | 63/63 | 14/14 | 22/22 |
| Fully correct (value, unit, form, pool, measured/derived) | 0.98 | 0.71 | 0.91 |
| Value accuracy | 1.00 | 1.00 | 1.00 (Cu/B read correctly from the image) |
| Unit / form accuracy | 1.00 | 1.00 | 0.95 |
| Measured/derived correct | 0.98 | 1.00 | 1.00 |
| Pool accuracy | 1.00 | 0.71 | 0.95 |
| Method accuracy | 0.76 | 1.00 | 0.95 |
| Lab ratings matching the golden | 29 of 29 | 5 of 5 | 10 of 10 |
| Hallucinations / advice leakage | 0 / 0 | 0 / 0 | 0 / 0 |
| Recommendations | 33/33 | 4/4 | – |
| Cost / latency | $0.048 / 227 s (one repair round) | $0.009 / 52 s | $0.008 / 48 s |

**Against the release gates (§6):** precision 1.00, recall 1.00, hallucinations 0 and advice leakage 0 pass; **fully correct 0.87 fails** the 0.95 gate. Every value and rating is right; the misses are classification fields (pool, method), with three causes listed below.

**Input modes, prompt v2, all three reports** ([comparison](results/comparison.md)):

| | text | image | hybrid |
|---|---|---|---|
| Fully correct | 0.96 | 0.88 | 0.87 |
| Lab ratings correct | **0.00** | 0.87 | **1.00** |
| Recommendations found | 1.00 | **0.50** | 1.00 |
| Pool / method accuracy | 0.98 / 0.92 | 0.89 / 0.92 | 0.89 / 0.91 |
| Failed runs | Eurofins once (broken JSON; retry worked) | 0 | 0 |
| Cost, 3 reports | $0.057 | $0.056 | $0.064 |

Hybrid stays the default: it is the only mode with every rating and every recommendation. Text-only got Penn State's pools right from the same text that hybrid also receives, so hybrid's pool misses are a prompt issue, not a reading limit.

**Prompt v1 → v2** (same model and mode; measured before AGRI and Eurofins were verified; v1 outputs are in git history). v2 adds two general rules: a value the lab calculated is `derived` even when the report does not say so (oxide restating an element result, per-area amounts, base saturation, ratios; CEC by summation stays `measured`), and every rated measurement gets its rating, checked row by row against the rating graphics.

| | v1 | v2 |
|---|---|---|
| Recall / precision | 1.00 / 1.00 | 1.00 / 1.00 |
| Fully correct | 0.86 | 0.88 |
| Lab ratings correct | 0.60 (Eurofins 0 of 29) | **1.00** (Eurofins 29 of 29) |
| Derived values found | 0.48 | 1.00 |
| Measured/derived correct | 0.87 | 0.99 |
| Method accuracy | 0.80 | 0.93 |
| Pool accuracy | 0.98 | 0.89 |
| Cost, 3 reports | $0.060 | $0.043 |

The v2 rules were written after looking at errors on these same three reports, so the gain is optimistic; the held-out report is the real test. Re-running v2 gave fully correct 0.87 instead of 0.88, with two small new AGRI errors: run-to-run variation is one or two values.

Drafting the golden labels with Opus cost $1.34 for the three reports (one-time). The full re-run of the three modes on the three reports cost $0.18.

**Errors found** (hybrid, prompt v2)
- **Fixed by prompt v2:** with v1, Haiku returned no ratings on Eurofins (Opus read 29), marked Penn State's oxide summary values and AGRI's ratios `measured` instead of `derived`, and missed Penn State's pH rating.
- **Pool from a table header:** Penn State's K, Mg, Ca and acidity get no pool, but the table header says "Exchangeable Cations". Same in every image-based run; text-only gets it right. AGRI's "Azoto Totale" likewise loses the pool `total`. Candidate prompt fix: "a header or label that names the pool applies to every value under it".
- **Oxide rule too broad:** Eurofins "P-soil stock 40 mg P2O5/100 g" is its own test (PAL) but is marked `derived`, because another test reports phosphorus. Candidate fix: derived only when the oxide restates the *same* test.
- **Method alias:** Eurofins' `Em: CCL3` is not mapped to CaCl2 (14 rows), in every mode. Opus mapped it. Left to a code alias table on purpose, not to the prompt.
- **Long reports:** Eurofins needed a repair round in every mode (invalid first JSON), and text mode failed once. Long outputs are the reliability risk.

**Known limits**
- **The checks catch unreadable and invented values, not miscoding.** None of the errors above was routed to review (catch rate 0). Fixes: a lab-method alias table in code (`Em: CCL3 → cacl2_0_01m`), grown from grower corrections; and a completeness check (a report with rating bars but no ratings extracted goes to review). Each is measured by the same eval.
- **The test set is three reports, one run per configuration.** Differences of one or two values are noise (a re-run already moved two AGRI values). These numbers show the harness works; they are not evidence of production quality.
- **Grounding does not run on scans and photos** until there is an OCR step.
- **The task allows a photo as input, but the test set has no photo.** That is the first slice to add.

## 8. Integration

AygiGen's agent harness calls the extractor as one tool: `extract_soil_report(file_id) → proposals JSON`. The CLI wraps the same function.

1. **Upload.** The file goes to object storage (private, encrypted). A job is queued, because a call takes 40–200 s, so the work is asynchronous and the UI shows progress.
2. **Extract + check.** The pipeline returns the proposals with `review.route` and per-item issues.
3. **Confirm screen.** Every proposed value is shown next to the page crop it came from (`source.page` + text; `bbox` when available). Items with issues are highlighted. Recommendations and notes appear in a separate section. Grower actions per value: confirm, edit, or reject.
4. **Store** only confirmed values, keeping the raw values, codes, method and the link to the report. Values in different methods are never merged into one series.
5. **Reject path.** For `rejected` documents (not a soil report), the grower is told why and nothing is stored.

## 9. Regression

- Every change to the prompt, model, schema or code runs the eval on the full golden set (`python -m evals.run all --name <run>`) in CI.
- The gate is §6: a release cannot lower any metric or slice beyond noise.
- Every output records `model`, `prompt_version` and `input_mode`, so any production error can be traced to the exact configuration and replayed.
- A new model version (e.g. a Haiku update) is just another run name; it is adopted only if it passes the same gate.
- Golden labels are versioned with the code. A guideline change re-labels the affected rows, and the change is visible in the diff.

## 10. Monitoring and feedback loop

**Monitor** (per lab, language and format):
- **Edit rate**: the share of proposed values the grower changes. This is the best production proxy for accuracy.
- Reject rate and needs-review rate.
- Schema-repair rate, refusal rate, latency and cost per report.
- Share of `other` / `unknown` codes. A spike means a new lab or method is missing from the vocabulary.
- Drift: new labs, languages or layouts appearing.

**Feedback loop.**
1. Grower edits are logged as `(proposal, correction, page crop)`.
2. Frequent corrections are triaged weekly:
   - vocabulary or alias gap → add it to code (e.g. `Em: CCL3`);
   - prompt rule unclear → change the prompt and bump `prompt_version`;
   - model limit → evaluate a bigger model.
3. Corrected reports, with personal data redacted and with consent, are added to the test set as regression cases, labelled through the same two-annotator process.
4. The eval gate makes sure each fix does not break anything else.

## 11. What I would do next

1. Add the method alias table and prompt v3 with the two candidate fixes from §7 (pool from headers and labels, oxide only within the same test); run each configuration several times to measure variance.
2. Make the checks catch classification errors (catch rate is 0 today): a completeness check (rating bars on the page but no ratings extracted), and a check that a pool word printed in a header reaches the values under it.
3. Run Sonnet 5.5 as the feature model only if Haiku still fails the gates after 1–2.
4. Split long reports into page groups to cut repair rounds and latency (Eurofins: 227 s, one repair round).
5. Add photo and scan slices (phone photos of the 3 reports) and an OCR text source for grounding.
6. Add multi-sample and non-soil reports to the test set.
