# Eval: haiku55_hybrid

Model `claude-haiku-5-5`, mode `hybrid`, effort `medium`, prompt `v1`.

Golden labels drafted by `claude-opus-5-5`.

**Scored against DRAFT golden labels for agri_it, eurofins_nl (not yet human-verified). Treat these numbers as provisional.**

| Metric | All | agri_it | eurofins_nl | psu_us |
|---|---|---|---|---|
| precision | 1.00 | 1.00 | 1.00 | 1.00 |
| recall | 1.00 | 1.00 | 1.00 | 1.00 |
| f1 | 1.00 | 1.00 | 1.00 | 1.00 |
| fully_correct_of_gold | 0.86 | 0.86 | 1.00 | 0.71 |
| value_accuracy | 1.00 | 1.00 | 1.00 | 1.00 |
| unit_accuracy | 1.00 | 1.00 | 1.00 | 1.00 |
| pool_accuracy | 0.98 | 0.95 | 1.00 | 1.00 |
| method_accuracy | 0.80 | 0.91 | 0.78 | 0.71 |
| value_type_accuracy | 0.87 | 0.91 | 1.00 | 0.71 |
| provenance_page_accuracy | 1.00 | 1.00 | 1.00 | 1.00 |
| rating_accuracy | 0.60 | 1.00 | 0.00 | 0.80 |
| range_accuracy | 1.00 | - | 1.00 | - |
| derived_found | 0.48 | 0.00 | 1.00 | 0.43 |
| hallucination_rate | 0.00 | 0.00 | 0.00 | 0.00 |
| advice_leakage | 0 | 0 | 0 | 0 |
| rec_precision | 0.99 | - | 0.97 | 1.00 |
| rec_recall | 1.00 | - | 1.00 | 1.00 |
| review_catch_rate | 0.00 | 0.00 | - | 0.00 |
| review_false_alarm_rate | 0.06 | 0.16 | 0.02 | 0.00 |
| route | | needs_review | needs_review | auto_ok |
| counts pred/gold/matched | 99/99/99 | 22/22/22 | 63/63/63 | 14/14/14 |
| cost USD | 0.060 | 0.01 | 0.04 | 0.01 |
| latency s | 101 (mean) | 44 | 205 | 55 |

## Report-level fields

| Field | agri_it | eurofins_nl | psu_us |
|---|---|---|---|
| document_type | yes | yes | yes |
| lab_country | yes | yes | yes |
| report_language | yes | yes | yes |
| report_date | yes | yes | yes |
| sampling_date | yes | yes | yes |
| depth | yes | yes | yes |

## Errors

### agri_it  (golden: DRAFT (not human-verified))
- **field_errors** (3): m6~m9 c_n_ratio: method, value_type; m7~m10 mg_k_ratio: method, value_type; m12~m12 n_total: pool

### eurofins_nl  (golden: DRAFT (not human-verified))
- **field_errors** (14): m2~m2 s: method; m4~m4 p: method; m7~m7 k: method; m11~m11 mg: method; m13~m13 na: method; m15~m15 si: method; m16~m16 fe: method; m17~m17 zn: method; m18~m18 mn: method; m19~m19 cu: method; m20~m20 co: method; m21~m21 b: method; m22~m22 mo: method; m23~m23 se: method

### psu_us  (golden: verified)
- **field_errors** (4): m11~m3 p: method, value_type; m12~m12 k: method, value_type; m13~m13 mg: method, value_type; m14~m14 ca: method, value_type

