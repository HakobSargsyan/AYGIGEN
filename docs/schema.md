# Output schema (v1)

Machine-readable schema: [`schema/soil_report.schema.json`](../schema/soil_report.schema.json) (JSON Schema 2020-12).
Illustrative example: [`schema/examples/psu_us.partial.example.json`](../schema/examples/psu_us.partial.example.json). It is a partial, hand-written example used to test the schema. It is **not** a golden label. Golden labels are drafted by the golden model (Claude Opus 5.5) and checked by a person in Phase 2 (see [annotation_guideline.md](annotation_guideline.md)).

Every design choice below traces back to a finding in the [report survey](report_survey.md). Section numbers like 2.4 and F2 refer to that survey.

---

## 1. Principles

1. **Proposals, not facts.** The output is a set of *proposals* that the grower confirms. Nothing is stored without confirmation.
2. **Raw + code, side by side.** Every interpreted field keeps what was printed (`raw`) next to our canonical reading (`code`, `number`). A reviewer can always see what the lab actually wrote, and an error in normalisation never destroys the original.
3. **The model reads; code converts.** The LLM extracts raw values and proposes codes. Unit conversion (`normalized`) is done by deterministic code, using a small whitelist of safe conversions. The model never does arithmetic on values.
4. **Measurements and advice never mix.** `measurements[]`, `recommendations[]` and `lab_notes[]` are separate arrays. A recommendation row that looks like a result (same nutrient, same unit, survey 2.5) still goes to `recommendations[]`.
5. **Every value has provenance.** `source.page` + `source.text` (a verbatim snippet that is *visible* on the page). This enables the grounding check (§6) and the "show me where this came from" link in the UI.
6. **Nothing is assumed.** If the report does not say the method, depth, chemical form or rating, the field is `null` / `unknown`, and a warning is raised where the gap matters. The model must not fill gaps with typical values.
7. **Strict shape.** `additionalProperties: false` everywhere, and nullable fields are *required*, not optional. This works with structured-output modes of LLM APIs and makes "missing" explicit (`null`) rather than ambiguous (field absent).

## 2. Structure at a glance

```
document        file name, page count, input type (pdf_text | pdf_scan | photo)
report          document_type, lab name + country, language, report id, dates
samples[]       s1, s2…: lab ref, field name, depth, sampling date
measurements[]  m1, m2…: analyte, method, value, unit, value_type, range, rating, source
recommendations[] r1…: basis (soil/crop), nutrient, amount, unit, crop, horizon, source
lab_notes[]     n1…: free-text advice, verbatim
warnings[]      coded issues for review (ambiguous date, missing depth, skipped content…)
extraction      model, prompt version, latency, cost (filled by the pipeline)
```

## 3. Measurement fields and why they exist

| Field | Why | Survey |
|---|---|---|
| `analyte.raw` / `analyte.code` | Names differ in every report (`Fosforo assim. P`, `P-plant available`, `²P`). The code is a closed list, so the backend can map it to its own model | 2.1 |
| `analyte.pool` | Eurofins reports the same element twice, as *plant available* and *soil stock*, sometimes by the same method. The pool is filled only when stated | 2.1, F2 |
| `method.raw` / `method.code` / `method.source` | The same P is measured by Olsen, Mehlich-3, CaCl2 and P-AL, and the numbers are not comparable. The method is often printed far from the value (footer, numbered legend), so it gets its own provenance | 2.3 |
| `value.raw` / `value.number` / `value.qualifier` | Decimal comma (`3,9`), detection limits (`< 140`). With `<`, `number` is the limit | 2.4, F4 |
| `unit.raw` / `unit.code` / `unit.expressed_as` | ppm, ‰, mmol+/kg, kg/ha, lb/A… `expressed_as` keeps element vs oxide (P vs P2O5), which changes the number by ×2.29 | 2.2 |
| `value_type` + `derived_from` | Eurofins p.1 (kg/ha) is calculated from p.7 (mg/kg). Penn State P2O5 160 lb/A comes from P 70 lb/A. Both are kept, linked, and labelled, so the eval does not count them as duplicates or hallucinations | F2 |
| `reference_range` | Target ranges are printed right next to results (`2,6 - 4,3`) and contain `<` / `>` too. Capturing them explicitly stops them from being read as values | F3, 2.4 |
| `lab_rating` (`level`, `rating_source`) | All three labs rate values only as bar graphics. We store the lab's rating, marked `graphic` (lower trust). We never compute our own | 2.5 |
| `flags` | `indicative` (Eurofins `ind)`), `accredited` (RvA `Q`), `hidden_in_prose` (e.g. a value inside explanatory text) | F4 |
| `category` | v1 scope is `chemical` + `physical`. Biology and soil-structure scores are skipped with a warning | F5 |
| `source` | Page + verbatim visible text (+ optional bbox) | F1 |
| `normalized` | Filled by code, only via safe conversions (§5) | 2.2 |

## 4. Rules the extractor (and the annotators) follow

These rules are shared by the prompt and the Phase 2 annotation guideline, so the model and the golden labels follow the same contract.

1. **One measurement per printed value, per sample.** If the *same* value with the same unit is printed twice (e.g. Penn State pH 7.0 at the top and in the lab table), emit it once. Prefer the lab results table as `source`, but keep the rating from the summary bar.
2. **Different unit or chemical form = different measurement.** Penn State P2O5 160 lb/A (derived) and P 70 lb/A (measured) are two measurements linked by `derived_from`.
3. **Empty cells are not values.** Penn State "Optional Tests" (Organic Matter, Nitrate-N, Soluble salts) are empty: they are not emitted.
4. **Numbers in prose are not measurements**, unless they are clearly a result of this sample. In that case they get the `hidden_in_prose` flag (Eurofins "P-supplying capacity is 15"; this specific one is out of the v1 vocabulary, so it is skipped).
5. **Read the visible page, not the text layer.** AGRI's text layer puts Cu and B values on the wrong lines (F1). The image is the truth.
6. **Labels decide, positions don't.** Depth is the value next to "Soil layer:" (Eurofins p.6), not any `20 - 30` on the page. On p.1 that string is a target range.
7. **Never use the file name as data.** AGRI's file name says `A6-45cm`, but the report prints neither, so `field_name` and `depth` come only from the document.
8. **Lab country ≠ language ≠ field location** (F7). `lab_country` is where the lab is. The field location is not extracted in v1.
9. **No personal data.** Grower name, address and phone numbers are not part of the schema (F8). The schema has no field for them, so they cannot leak into the output.

## 5. Units: safe conversions only

`normalized` is filled by code, never by the model, and only for these conversions:

| From | To | Factor |
|---|---|---|
| ppm | mg/kg | 1 |
| µg/kg | mg/kg | 0.001 |
| g/kg | mg/kg | 1000 |
| mg/100g | mg/kg | 10 |
| ‰ | % | 0.1 |
| meq/100g | cmol(+)/kg | 1 |
| mmol(+)/kg | cmol(+)/kg | 0.1 |
| mmhos/cm, mS/cm | dS/m | 1 |
| oxide → element (P2O5→P, K2O→K, CaO→Ca, MgO→Mg) | same unit | 0.4364, 0.8301, 0.7147, 0.6031 |

**Never converted:**
- **per-area ↔ concentration** (kg/ha, g/ha, lb/acre ↔ mg/kg). This needs depth and bulk density, which are often missing or supplied by the client.
- **between extraction methods** (Olsen ↔ Mehlich-3 ↔ CaCl2 ↔ P-AL). There is no universal factor; it depends on the soil.
- **mmol/l** (Eurofins Ca-plant available) to anything.

When no safe conversion exists, `normalized` is `null` and the backend stores the reported unit.

`normalized` is always in **element form**: a P2O5 value is multiplied by 0.4364 and reported as P. Per-area values keep their per-area unit (only the oxide factor applies).

## 6. How the backend checks a proposal

The schema is designed so that each check is cheap and deterministic:

1. **Schema validity.** JSON Schema validation. A failure triggers one repair retry, then `needs_review`.
2. **Grounding.** After whitespace normalisation, `source.text` must appear on page `source.page`, and `value.raw` must appear inside `source.text`. For scans and photos the page text comes from OCR. This is the main hallucination detector. Tested on the example: 13/13 snippets were found on the page.
   *Known limit:* on AGRI the text layer is misaligned (F1), so a snippet can be correct on the image but split differently in the text layer. Grounding therefore checks tokens (value and label both on the page), not exact row order, and a mismatch routes the value to review instead of rejecting it.
3. **Vocabulary.** `(analyte.code, unit.code)` must be an allowed pair (e.g. pH has no unit, CEC is in cmol/meq/mmol).
4. **Plausibility.** Per-analyte ranges, e.g. pH 3–10, texture fractions 0–100 % and summing to about 100.
5. **Consistency.** `derived_from` ids exist. `sample_id` exists. A `<` qualifier has a number.

Every problem is written to the output's `review.issues` as `{item_id, check, severity, message}`, and the document gets a route: `auto_ok` (no issue of severity `review` or `error`), `needs_review`, or `rejected` (not a soil test report). Either way, the grower confirms before anything is stored. `review` and `extraction` (model, prompt version, tokens, latency, cost) are filled by the pipeline, never by the model.

## 7. Defaults for the open questions (to confirm with experts)

The survey (§5) left five questions for product and domain experts. v1 picks a default for each, so we can build now. Each one is a single switch to change later.

| Question | v1 default | Why |
|---|---|---|
| Scope: biology / physics? | Chemistry + basic physics (texture, carbonate, bulk density). Biology and structure scores skipped with `out_of_scope_skipped` | These are the values AygiGen can act on. Biology has no shared vocabulary across labs |
| Derived vs measured: which does the grower see? | Both are extracted and linked. The UI shows `measured` by default | Losing either one loses information. Linking them makes the choice a UI decision |
| Lab ratings: store or compute? | Store the lab's rating, marked `graphic`. Never compute our own | Our own rating is agronomic advice (out of scope) and a liability question |
| Is depth required? | No. Optional, with a `depth_missing` warning | Missing in 2 of 3 reports. Rejecting those would block most growers |
| Link reports by field (`A6`)? | Not in v1. `field_name` is extracted raw. Linking is a backend feature | Needs grower confirmation of which field is which |

## 8. Out of scope for v1

- AygiGen's own agronomic advice or ratings.
- Conversion between extraction methods, and per-area ↔ concentration conversion.
- Plant tissue, water and manure analyses. These are detected and rejected (`document_type: not_a_soil_test_report`).
- Biological and soil-structure indicators (skipped with a warning).
- Handwritten values (flagged `illegible`, routed to review).
- Field location / GPS, and any personal data.

## 9. How the eval uses this schema

- **Match key** for precision/recall: `(sample, analyte.code, pool, unit.code, expressed_as, value_type)`. A measured and a derived value are different items, so they can't be confused with duplicates.
- **Value correct:** `qualifier` equal and `number` within a small relative tolerance (0.5 %, for rounding).
- **Unit / method accuracy:** `unit.code`, `expressed_as` and `method.code` compared on matched items.
- **Hallucination:** a predicted value whose grounding check fails, or that has no golden match and does not appear on the page.
- **Advice leakage:** any golden recommendation that shows up in `measurements[]`, or the other way round.
- **Provenance accuracy:** the predicted `source.page` equals the golden page.
