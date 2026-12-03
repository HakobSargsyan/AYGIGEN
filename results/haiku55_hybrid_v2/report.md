# Eval: haiku55_hybrid_v2

Model `claude-haiku-5-5`, mode `hybrid`, effort `medium`, prompt `v2`.

Golden labels drafted by `claude-opus-5-5`.

| Metric | All | agri_it | eurofins_nl | psu_us |
|---|---|---|---|---|
| precision | 1.00 | 1.00 | 1.00 | 1.00 |
| recall | 1.00 | 1.00 | 1.00 | 1.00 |
| f1 | 1.00 | 1.00 | 1.00 | 1.00 |
| fully_correct_of_gold | 0.87 | 0.91 | 0.98 | 0.71 |
| value_accuracy | 1.00 | 1.00 | 1.00 | 1.00 |
| unit_accuracy | 0.98 | 0.95 | 1.00 | 1.00 |
| pool_accuracy | 0.89 | 0.95 | 1.00 | 0.71 |
| method_accuracy | 0.91 | 0.95 | 0.76 | 1.00 |
| value_type_accuracy | 0.99 | 1.00 | 0.98 | 1.00 |
| provenance_page_accuracy | 1.00 | 1.00 | 1.00 | 1.00 |
| rating_accuracy | 1.00 | 1.00 | 1.00 | 1.00 |
| range_accuracy | 1.00 | - | 1.00 | - |
| derived_found | 1.00 | 1.00 | 1.00 | 1.00 |
| hallucination_rate | 0.00 | 0.00 | 0.00 | 0.00 |
| advice_leakage | 0 | 0 | 0 | 0 |
| rec_precision | 1.00 | - | 1.00 | 1.00 |
| rec_recall | 1.00 | - | 1.00 | 1.00 |
| review_catch_rate | 0.00 | 0.00 | 0.00 | 0.00 |
| review_false_alarm_rate | 0.05 | 0.10 | 0.05 | 0.00 |
| route | | needs_review | needs_review | auto_ok |
| counts pred/gold/matched | 99/99/99 | 22/22/22 | 63/63/63 | 14/14/14 |
| cost USD | 0.064 | 0.01 | 0.05 | 0.01 |
| latency s | 109 (mean) | 48 | 227 | 52 |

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

### agri_it  (golden: verified)
- **field_errors** (3): m8~m8 cec: method; m6~m6 carbonate_total: unit; m12~m12 n_total: pool

### eurofins_nl  (golden: verified)
- **field_errors** (15): m2~m2 s: method; m4~m4 p: method; m7~m7 k: method; m11~m11 mg: method; m13~m13 na: method; m15~m15 si: method; m16~m16 fe: method; m17~m17 zn: method; m18~m18 mn: method; m19~m19 cu: method; m20~m20 co: method; m21~m21 b: method; m22~m22 mo: method; m23~m23 se: method; m5~m5 p: method, value_type

### psu_us  (golden: verified)
- **field_errors** (4): m4~m5 k: pool; m6~m6 mg: pool; m8~m7 ca: pool; m10~m4 exchangeable_acidity: pool

