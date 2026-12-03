# Annotation guideline: golden labels (v1)

The golden labels are the ground truth the extractor is scored against. They must describe **what is on the page**, checked by a person against the page image. They are never just model output.

This guideline and the extraction prompt share the same rules ([`docs/schema.md`](schema.md) §4). If the two disagree, fix both.

---

## 1. Workflow

```
PDF ──(GOLDEN_MODEL, e.g. Opus)──► draft sheets ──(person checks every row against the PAGE)──► verified sheets ──(build_golden.py)──► golden JSON
```

1. Draft: `python tools/make_golden.py [report_id]`. The golden model (strong, and **not** the model being evaluated) reads the report and writes `data/golden/<report_id>/` with:
   - `measurements.csv`: one row per measured or derived value
   - `recommendations.csv`: one row per quantified lab recommendation
   - `report.json`: report metadata and samples (`_drafted_by` names the model)
   - `review_first.txt`: rows the pipeline's own checks flagged. **Read it first.**
   - `model_output.json`: the model's raw output, kept for reference
2. Open each CSV next to the visible page (the PDF or `data/report_images/…`). Check **every row against the page, not against copied PDF text.** The text layer can be wrong (AGRI Cu/B).
3. Fix wrong cells, add rows the model missed, delete rows that should not exist. Check the ratings against the bar graphics.
4. Set `verified` to `y` on each row you have checked, in **both** `measurements.csv` and `recommendations.csv` (a sheet with no rows needs nothing). In `report.json`, set `"verified": true`. To mark a whole checked sheet at once, use the command in the README ("Check the golden labels yourself").
5. Build: `python tools/build_golden.py`. It refuses unverified rows, validates against the schema, runs the grounding check, and writes `data/golden/<report_id>.golden.json`.

> **Why an LLM draft?** About 100 rows across 3 reports, and any new lab adds more. Typing them by hand is slow and error-prone, and a hand-written parser only works for layouts it was written for. A strong model drafts every layout the same way.
> **Why a person still reviews.** The golden model and the evaluated model can share a mistake (same family), and a shared mistake would be counted as correct. **Anchoring risk:** a drafted value looks right even when it is wrong. Counter-measures: check against the page, start with `review_first.txt`, look for the known traps in §5, and look for *missing* rows, not only wrong ones.

## 2. What is a measurement

A **measurement** is a value the lab reports **about this soil sample**: a number (or a `<` / `>` limit) with an analyte, and usually a unit.

| Is a measurement | Is NOT a measurement |
|---|---|
| A result in a results table | A target / optimal range next to a result (`2,6 - 4,3`) → goes into `range_*` of that row |
| A value calculated by the lab from another value (→ `value_type = derived`) | A recommended amount to apply (→ `recommendations.csv`) |
| A value printed in prose that is clearly this sample's result (flag `hidden_in_prose`) | A threshold in advice text ("above about 310 lbs P2O5/acre") |
| | An empty cell (Penn State "Optional Tests") |
| | Yield assumptions, moisture points, scores, biology (out of scope v1) |

**In scope (v1):** the analytes listed in `analyte.code` of [the schema](../schema/soil_report.schema.json). Anything else is out of scope. Do not add a row for it. The model lists what it skipped in an `out_of_scope_skipped` warning (in `report.json`), so you can confirm nothing in scope was dropped.

## 3. Columns: `measurements.csv`

| Column | How to fill |
|---|---|
| `id` | `m1`, `m2`… Unique within the report. Keep ids stable once referenced. |
| `sample_id` | `s1` (all three reports have one sample). |
| `page` | Page where the value is printed (1-based). |
| `alt_pages` | Other pages where the **same** value with the same unit is printed (e.g. Eurofins p.1 repeats pH from p.7). The eval accepts any of these pages. `;`-separated. |
| `category` | `chemical` or `physical` (texture, bulk density, carbonate). |
| `analyte_raw` | Name **exactly as printed**, original language. |
| `analyte_code` | Canonical code from the schema list. |
| `pool` | `available`, `exchangeable`, `stock`, `total`, or empty. **Only if the report says it** ("plant available", "soil stock", "scambiabile", "assimilabile"). |
| `method_raw` | Method text as printed (footer, legend or row). Empty if not stated. |
| `method_code` | From the schema list. `unknown` if not stated. `calculated` for lab-derived values. |
| `method_page` | Page where the method text is printed. |
| `value_raw` | As printed, including `<` and decimal comma: `< 140`, `3,9`. |
| `number` | Parsed number with a dot: `140`, `3.9`. |
| `qualifier` | `=`, `<`, `>`, `<=`, `>=`. |
| `unit_raw` | Unit as printed. Empty if none (pH, ratios). |
| `unit_code` | From the schema list. Use `pH` for pH, `ratio` for ratios. |
| `expressed_as` | Chemical form, **only if printed**: `P2O5`, `K2O`, `P`, `CaCO3`… |
| `value_type` | `measured`, or `derived` (the lab calculated it from another value it also reports), even if the report does not say so: an oxide printed in addition to a result for the same element, a per-area amount from a concentration, base saturation %, any ratio of two results. An oxide that is the only form printed is `measured`. CEC by summation of cations is `measured`, with method `summation_of_cations`. |
| `derived_from` | Ids of the measured rows it was calculated from, `;`-separated, if identifiable. |
| `range_raw`, `range_low`, `range_high` | The lab's target range for this value, if printed next to it. `> 6,4` → low `6.4`, high empty. |
| `rating_label` | Text of the category the bar/marker points to, from the column header (`NORMALE`, `rath.low`, `Optimum`). **Read from the image.** Empty if no rating is shown. |
| `rating_level` | `very_low`, `low`, `medium`, `high`, `very_high` (see §4). |
| `rating_source` | `graphic` (bar or marker) or `text` (printed word). |
| `flags` | `indicative`, `accredited`, `illegible`, `hidden_in_prose`, `;`-separated. |
| `source_text` | Shortest verbatim snippet that contains the value, as you **see** it on the page: `Fosforo assim. P ppm 12`. |
| `verified` | `y` once checked against the image. |
| `note` | Anything unusual. Free text. |

## 4. Rating levels

Map each lab's scale to five levels. Use the column the bar **ends in**.

| Lab | very_low | low | medium | high | very_high |
|---|---|---|---|---|---|
| AGRI | M.BAS. | BASSO | NORMALE | ALTO | M.ALTO |
| Eurofins | low | rath.low | good | rath.high | high |
| Penn State | — | Deficient | Optimum | Exceeds Crop Needs | — |

If the bar is too ambiguous to read, leave the rating empty and write why in `note`.

## 5. Rules and known traps

1. **Image beats text layer.** AGRI: Cu and B values sit one line *above* their labels in the text layer, so their source text is not found by the grounding check (a `WARN`). Confirm them on the page (it shows Cu 1,1 and B 0,5).
2. **Same value printed twice = one row.** Same analyte, same value, same unit → one row. Put the lab-results page in `page`, the other in `alt_pages`, and take range and rating from wherever they are printed. (Eurofins pH, OM, C-organic, carbonate, texture, CEC on p.1 and p.7. Penn State pH in the summary and in the table.)
3. **Different unit or form = different row.** Eurofins P-plant available `3,9 kg P/ha` (p.1, derived) and `2,7 mg P/kg` (p.7, measured). Penn State `P2O5 160 lb/A` (derived) and `P 70 lb/A` (measured).
4. **Ranges are not values.** Eurofins `20 - 30` on p.1 is a target range. Depth `20 - 30 cm` is only the value next to "Soil layer:" on p.6.
5. **Recommendations look like results.** Eurofins p.2 "Potassium (K2O) 230 kg/ha" is a recommendation. It goes to `recommendations.csv`, never to `measurements.csv`.
6. **Superscript method digits.** Penn State `²P lb/A`: the `2` points to method 2 in the "Test Methods" legend (Mehlich 3). It is not a value.
7. **Hidden text.** AGRI's text layer has a line (`EDRC 10/02/2022 Tumasyan 8,24 8 4`) that is not visible on the page. Not a measurement.
8. **Never use the file name.** `A6-45cm` in the AGRI file name is not printed in the report. No depth for AGRI.
9. **Indicative values.** Eurofins `ind)` → flag `indicative`. RvA `Q` → flag `accredited`.

## 6. `recommendations.csv`

One row per quantified recommendation (nutrient × crop). `basis` is `soil`, `crop` or `unspecified`. A printed `0` or `NONE` **is** a recommendation (the lab says "apply nothing"): `number` 0. Empty cells (Eurofins Sodium) are not rows. Text-only advice ("See the explanation.") is a row with `number` empty and the text in `amount_raw`.

## 7. `report.json`

Lab name, lab country (ISO 2 letters), report language, report id, dates (`raw`, `iso`, `ambiguous`), samples with depth. A date is `ambiguous: true` only if the day/month order cannot be proven from the document. (AGRI `28/02/2022` proves DD/MM. Penn State `06/11/2014` proves nothing.)

## 8. At production scale (not done for v1)

- Two annotators per report, inter-annotator agreement measured per field, disagreements resolved by an agronomist.
- The agronomist owns the analyte, method and unit vocabularies. Product owns the error-severity table (a wrong number is worse than a missing rating).
- Golden sets are stratified by lab, country, language and format (digital PDF, scan, phone photo).
- The test split is never used to tune prompts.
