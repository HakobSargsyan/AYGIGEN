# Report Survey — what the example soil lab reports look like

**Purpose:** study the example reports before designing the output schema, so the schema comes from real data and not from assumptions.
**Scope:** the 3 provided reports.
**Method:** Claude Code read the full text layer of every page (`pdftotext -layout`) and the rendered page images (200 DPI), then compared what the text layer says with what a person sees on the page. A human reviewer checks the key claims against the PDFs (section 5).
**Date:** 2026-12-02

---

## 1. Inventory

| ID | File | Lab (country) | Language | Pages | Sample | Client / field location |
|---|---|---|---|---|---|---|
| `agri_it` | `reports/AGRI Italy, Soil, 2022, A6-45cm.pdf` | AGRI 2000 Italia (IT) | Italian | 1 | code `IT30415`, parcel "Tumasyan" | Armenia |
| `eurofins_nl` | `reports/Eurofins-Apple-Soil-SampleN4 A6 (1).PDF` | Eurofins Agro (NL) | English | 7 | "Sample N4: A6", order `501557/006515093` | Abovyan, Armenia |
| `psu_us` | `reports/sample-soil-test-report-for-tree-fruits.pdf` | Penn State AASL (US) | English | 2 | Lab # `S01-19627`, field "Back 40" | Pennsylvania, US (fictional sample farm) |

All three are digital PDFs with a text layer. Page images: `data/report_images/{orchard,en}/<report>/page-N.png`.

What each report contains:

| | Measurements | Target ranges | Lab rating | Recommendations | Free-text advice |
|---|---|---|---|---|---|
| `agri_it` | p.1 (22 values) | — | bars only (5 classes) | **none** | — |
| `eurofins_nl` | p.1–2 (derived, per ha) + p.7 (raw lab results) | p.1–2, as text | bars only (5 classes) | p.2 soil-based, p.3 crop-based (3 crops) | p.4–6 |
| `psu_us` | p.1 top (derived, lb/A) + p.1 bottom (lab results) | — | bars only (3 classes) | p.1 "Apples-Maintain" | p.1 messages + p.2 |

---

## 2. Phase 1 checklist, re-checked against the 3 reports

### 2.1 Analyte names: confirmed, they differ in every report

| Concept | `agri_it` | `eurofins_nl` | `psu_us` |
|---|---|---|---|
| Phosphorus | `Fosforo assim. P` | `P-plant available`, `P-soil stock` | `Phosphate (P2O5)`, `²P lb/A` |
| Potassium | `Potassio sc. K` | `K-plant available`, `K-soil stock` | `Potash (K2O)`, `²K` |
| Organic matter | `Sostanza Organica` | `Organic matter`, `C-organic` | `Organic Matter %` (column empty) |
| pH | `pH (Acqua)` | `Acidity (pH)` | `Soil pH`, `¹pH` |
| CEC | `C.S.C. (meq /100 g)` | `Cation Exch. Cap.(CEC)` | `⁴CEC` |
| Lime | `Calcare Totale`, `Calcare attivo` | `Carbonate lime` | `Limestone` (recommendation only) |

Notes:
- Eurofins has **two P concepts** (plant-available vs soil stock). These are different measurements, not synonyms.
- Penn State uses superscript digits (`¹pH`, `²P`, `⁴CEC`) that point to the method footnote. In the text layer they merge into the label (`2P lb/A`), which is a risk of reading `2` as a value.

→ Schema: `analyte_raw` (as printed) + `analyte_code` (canonical vocabulary).

### 2.2 Units: confirmed, and more varied than expected

| `agri_it` | `eurofins_nl` | `psu_us` |
|---|---|---|
| `ppm`, `%`, **`‰`** (per-mille, total N), `meq/100 g`, `dS/m`, `meq/meq` (ratio) | `kg N/ha`, `g Zn/ha` (p.1), `mg/kg`, `µg/kg`, `mg P2O5/100 g`, `mg P/100 g`, `mmol+/kg`, `mmol Ca/l` (p.7), `%`, `mm`, `score`, `kg/m³` | `lb/A`, `meq/100g`, `%`, `ppm`, `mmhos/cm` |

- **Per-area vs concentration:** Eurofins p.1 (kg/ha, g/ha) and Penn State top (lb/A) report per area. Converting to mg/kg needs depth and bulk density, so it is **not a safe conversion**.
- **Element vs oxide:** Penn State `Phosphate (P2O5) 160 lb/A` (top) vs `P lb/A 70` (lab table). These are the same fact (160 / 2.29 ≈ 70). Eurofins prints P-soil stock both as `40 mg P2O5/100 g` and `17 mg P/100 g`.
- The planned `lb/acre` appears as `lb/A`. The planned `cmol/kg` does not appear. Instead Eurofins uses `mmol+/kg` (10 mmol+/kg = 1 cmol/kg = 1 meq/100 g).
- Units without a value context: pH has no unit, C/N and Mg/K are ratios.

→ Keep `unit_raw`. Normalize only exact conversions (ppm ↔ mg/kg, ‰ → %, meq/100 g ↔ cmol/kg ↔ mmol+/kg ÷ 10, P ↔ P2O5, K ↔ K2O). Never per-area ↔ concentration.

### 2.3 Method: confirmed, and P is measured by four different methods across the three reports

| | P method | Other methods | Where the method is written |
|---|---|---|---|
| `agri_it` | **Olsen** (colorimetric) | pH water 1:2, Walkley-Black (OM), Kjeldahl (N), BaCl2 exchange (K, Ca, Mg, Na), DTPA Lindsay-Norvell (Fe, Mn, Zn, Cu), Azomethine-H (B), Bouyoucos (texture) | One **footer paragraph** ("METODI ANALISI"). It must be matched back to each row |
| `eurofins_nl` | **CaCl2** (plant available, `Em: CCL3`), **P-AL** (soil stock, `PAL1: Gw NEN 5793`) | Most other values are **NIRS estimates** (`Em: NIRS`) | Per row, column "Method", p.7 only |
| `psu_us` | **Mehlich-3 (ICP)** | pH 1:1 water, Mehlich buffer pH, CEC by summation | **Superscript footnotes** on column headers |

- Even pH differs: water 1:2 (IT), water 1:1 (US), NIRS estimate (NL).
- Eurofins marks which methods are accredited (`Q` = RvA accredited) and which value is indicative (`ind)`).

→ `method_raw` + `method_code` are first-class fields. `(analyte_code, method_code)` defines what a number means. We never convert across methods, so Olsen P 12 ppm and Mehlich-3 P are not comparable.

### 2.4 Detection limit: confirmed in Eurofins only

- `eurofins_nl` p.1: `Zn < 140 g/ha`, `Mn < 370 g/ha`, `H-saturation < 0,1 %`, `Al-saturation < 0,1 %`. p.2: `Microbial activity <1 mg N/kg`. p.7: `Zn < 100 µg/kg`, `Mn < 260 µg/kg`.
- `agri_it`, `psu_us`: no censored values.
- **Trap:** `>` and `<` also appear in **target ranges** (`Acidity (pH) target > 6,4`, `CEC target > 224`, `H-saturation target < 1,0`). These are not results.
- Related flag: `131210 ind)` (Si, p.7) means an *indicative* value.

→ `qualifier` (`<`, `>`) + `value` = the limit + `flags` (e.g. `indicative`).

### 2.5 Lab rating vs recommendation: confirmed, and they are easy to confuse

**Ratings exist in all three reports, but only as bar graphics:**
- `agri_it`: bars on a 5-class scale `M.BAS. / BASSO / NORMALE / ALTO / M.ALTO`, with no rating text.
- `eurofins_nl`: bars on a 5-class scale `low / rath.low / good / rath.high / high`, plus **numeric target ranges as text** (`2,6 - 4,3`).
- `psu_us`: bars on a 3-class scale `Deficient / Optimum / Exceeds Crop Needs`, with no rating text.

→ The text layer has **no rating at all**. Only the page image does. A rating is lab interpretation, not a measurement, so it is optional and always `needs_review` if read from a graphic. Eurofins target ranges are text and can be extracted reliably into `reference_range`.

**Recommendations:**
- `agri_it`: **none**. The schema must allow an empty recommendations block.
- `eurofins_nl`: p.2 *soil-based* (`Potassium (K2O) 230 kg/ha`, 4-year horizon) and p.3 *crop-based*, **one table per crop** (Apple Golden Delicious / Cherries Sweet / Walnut), with nutrients as oxides (P2O5, K2O, CaO, MgO, SO3, Na2O), plus long free-text explanations on p.4–6.
- `psu_us`: `RECOMMENDATIONS FOR: Apples-Maintain` with `Limestone NONE`, `Magnesium NONE`, `Phosphate (P2O5) 100 lb/A`, `Potash (K2O) 80 lb/A`, plus "MESSAGES" and p.2 general guidance.

**Traps:**
- Recommendation rows look exactly like measurement rows. `Phosphate (P2O5) 100 lb/A` (advice) sits a few lines below `Phosphate (P2O5) 160 lb/A` (measurement), with the **same nutrient and the same unit**. Eurofins soil-based recommendations are in kg/ha, the same unit as the p.1 measurements.
- Advice text contains numbers that are **generic thresholds, not results**: `above about 310 lbs P2O5/acre`, `K levels are above about 5% saturation` (psu_us p.2), `optimal pH of 6,7` (eurofins p.2), `P-supplying capacity is 15. The target range is 17 - 27` (eurofins p.4). The last one is actually a **measured value hidden in prose**.
- Eurofins p.3 has empty recommendation cells (Sodium) and non-numeric ones (`Manganese: See the explanation.`).

→ `recommendations[]` is separate from `measurements[]`, with `nutrient`, `amount`, `unit`, `crop`, `basis` (soil / crop), `horizon`, `text_original`. Lab messages go to `lab_notes[]` (free text, original language + English).

### 2.6 Multiple samples: **not confirmed**, since each report has exactly one sample

| | Sample ID | Field / block | Depth |
|---|---|---|---|
| `agri_it` | `IT30415` | parcel "Tumasyan" | **not in the document.** Only the *file name* says `45cm` |
| `eurofins_nl` | `Sample N4: A6`, order `501557/006515093` | `A6` (and client number) | `20 - 30 cm` (p.6 only) |
| `psu_us` | Lab # `S01-19627`, serial 55 | "Back 40", 40 acres, Centre county | **not stated**. p.2 talks about 8–12" and 12–18" as general advice |

- `A6` appears in both the AGRI file name (2022) and the Eurofins sample name (2024). It is probably **the same orchard block, tested by two labs, two years apart, at different depths**. This is a strong product use case (history per block) and a reason to keep `field_id` and `depth` explicit.
- The schema still uses `samples[]` + `sample_id` on every measurement, because multi-sample reports are common. But **our test set has no multi-sample case**, and this is a known gap.

---

## 3. Additional findings (not on the original checklist)

### F1. The text layer is not the visible page (`agri_it`)
- **Rows are misaligned.** In the text layer the values `1,1` and `0,5` appear *one line above* `Rame ass. Cu` and `Boro ass. B`. A text-only parser can assign Cu = 0,5, or B to nothing. The image shows Cu = 1,1 ppm, B = 0,5 ppm.
- **Hidden text.** The text layer has a line `EDRC 10/02/2022 Tumasyan 8,24 8 4 IT30415` at the top that is **not visible** on the rendered page (likely white or hidden spreadsheet cells).
→ Strong evidence for **image-based extraction**, or text + image together. Grounding must check the visible page, not only the text layer.

### F2. Derived vs measured duplicates (`eurofins_nl`, `psu_us`)
- Eurofins p.1 values (kg/ha, g/ha) are **calculated** from the p.7 lab results (mg/kg, µg/kg). The report says so: *"The values stated on page 1 and 2 under 'Results' are calculated from the above mentioned analysis results."* Example: P-plant available `3,9 kg P/ha` (p.1) ↔ `2,7 mg P/kg` (p.7).
- Penn State `P2O5 160 lb/A` (top, derived) ↔ `P 70 lb/A` (lab table, measured).
→ `value_type: measured | derived` + `derived_from`. The eval must not score these as duplicates or hallucinations. Proposal: the raw lab value is primary.

### F3. Target ranges sit next to results (`eurofins_nl`)
Every p.1 row is `Result | Target value`, e.g. `3,9 | 2,6 - 4,3`. The model can take a range bound as the value.
→ A dedicated `reference_range` field gives the model a correct place for it, and an eval check catches "value equals a range bound".

### F4. Number formats
- Decimal **comma** (IT, NL: `8,24`, `3,9`) vs decimal **point** (US: `7.0`).
- Text values: `NONE` (US recommendations).
- **Empty means not tested, not zero:** Penn State optional tests (Organic Matter, Nitrate-N, Soluble salts) are empty columns.
- Stray numbers that are not values: Penn State `210` (form or page code, bottom right), `Tree Fruit-1` (form name), `²` footnote digits.

### F5. Out-of-scope measurement families (`eurofins_nl`)
Biology (microbial biomass, fungal/bacterial ratio), physics (crumbling score, slaking, wind-erosion risk, water retention, field capacity, bulk density), and NIRS-estimated stocks.
→ Needs a scope decision with product (see section 4). The proposal for v1 is soil chemistry, texture, CEC, OM, pH and EC. Out-of-scope values are skipped **and counted in `warnings`**, so nothing disappears silently.

### F6. Dates: three formats, one of them ambiguous
- `agri_it`: `10/02/2022` (DD/MM/YYYY, Italy), with separate sampling, arrival, test start and test end dates.
- `eurofins_nl`: `07-11-2024` (DD-MM-YYYY), with sampling and report dates.
- `psu_us`: `06/11/2014`. In the US this is **MM/DD** (June 11), but it reads as 6 November elsewhere.
→ Normalize to ISO using the lab country as a locale hint, keep `date_raw`, and flag ambiguity.

### F7. Lab country ≠ language ≠ field location
`agri_it`: Italian lab, Italian language, field in Armenia. `eurofins_nl`: Dutch lab, English report, client in Armenia (the address is written `Armenië`, in Dutch).
→ Separate fields: `lab_name`, `lab_country`, `report_language`, `sample_location`.

### F8. Personal data
Names, phone numbers, client numbers and addresses appear in all three reports.
→ Not extracted beyond lab name and sample identifiers. Fixtures are anonymized before they are shared.

---

## 4. Schema implications

| Field | Source |
|---|---|
| `analyte_raw`, `analyte_code` | 2.1 |
| `unit_raw`, `unit` (safe conversions only) | 2.2 |
| `method_raw`, `method_code` | 2.3 |
| `value`, `value_raw`, `qualifier`, `flags` | 2.4, F4 |
| `lab_rating` (optional, `rating_source: text / graphic`), `reference_range` | 2.5, F3 |
| `recommendations[]` (`basis`, `crop`, `horizon`), `lab_notes[]` | 2.5 |
| `samples[]` (`sample_id`, `field_id`, `depth_cm`, `sampling_date`), `sample_id` per measurement | 2.6 |
| `value_type` (measured / derived), `derived_from` | F2 |
| `source.page`, `source.text` (verbatim, visible text), `source.bbox` (optional) | F1, provenance |
| report: `lab_name`, `lab_country`, `report_language`, `report_date`, `date_raw` | F6, F7 |
| `warnings[]` (skipped out-of-scope, ambiguous date, missing depth, empty optional tests) | F5, F6, 2.6 |

## 5. Open questions for product and domain experts

1. Scope: soil chemistry only, or also biology and physics (F5)?
2. When a value is shown both derived (per ha) and measured (mg/kg), which one does the grower see (F2)?
3. Do we store lab ratings read from bar graphics, or compute our own ratings from AygiGen reference ranges (2.5)? This affects trust and liability.
4. Is depth required for the backend to accept a report? It is missing in 2 of 3 reports (2.6).
5. Is `A6` the same block in both orchard reports? If so, the backend should link reports by field (2.6).

## 6. Known gaps in the 3-report test set

No non-Latin script, no scanned page or phone photo, no multi-sample report, and no report without results. These are covered in the design doc as the first test-set extensions. Photo versions of the 3 reports are the cheapest gap to close.

---

## 7. Human verification checklist

The reviewer opens the PDF, confirms each item, and ticks it.

- [ ] `agri_it`: P = 12 ppm by Olsen (method in footer), pH = 8,24, Cu = 1,1 ppm, B = 0,5 ppm, ratings shown as bars only
- [ ] `agri_it`: no recommendations anywhere, and depth not printed in the document
- [ ] `eurofins_nl`: P-plant available 3,9 kg P/ha (p.1) vs 2,7 mg P/kg (p.7), with the "calculated from" note on p.7
- [ ] `eurofins_nl`: `Zn < 140 g/ha` (p.1), depth `20 - 30 cm` (p.6)
- [ ] `eurofins_nl`: `Potassium (K2O) 230 kg/ha` on p.2 is a recommendation, not a measurement
- [ ] `psu_us`: P2O5 160 lb/A (top) vs P 70 lb/A (lab table), method Mehlich-3 via footnote ²
- [ ] `psu_us`: recommendation P2O5 100 lb/A, and Organic Matter / Nitrate-N / Soluble salts empty
