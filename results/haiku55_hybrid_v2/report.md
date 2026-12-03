# Eval: haiku55_hybrid_v2

Model `claude-haiku-5-5`, mode `hybrid`, effort `medium`, prompt `v2`.

Golden labels drafted by `claude-opus-5-5`.

**Scored against DRAFT golden labels for agri_it, eurofins_nl (not yet human-verified). Treat these numbers as provisional.**

| Metric | All | agri_it | eurofins_nl | psu_us |
|---|---|---|---|---|
| precision | 1.00 | 1.00 | 1.00 | 1.00 |
| recall | 1.00 | 1.00 | 1.00 | 1.00 |
| f1 | 1.00 | 1.00 | 1.00 | 1.00 |
| fully_correct_of_gold | 0.88 | 0.95 | 0.98 | 0.71 |
| value_accuracy | 1.00 | 1.00 | 1.00 | 1.00 |
| unit_accuracy | 1.00 | 1.00 | 1.00 | 1.00 |
| pool_accuracy | 0.89 | 0.95 | 1.00 | 0.71 |
| method_accuracy | 0.93 | 1.00 | 0.78 | 1.00 |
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
| review_false_alarm_rate | 0.05 | 0.14 | 0.02 | 0.00 |
| route | | needs_review | needs_review | auto_ok |
| counts pred/gold/matched | 99/99/99 | 22/22/22 | 63/63/63 | 14/14/14 |
| cost USD | 0.043 | 0.01 | 0.03 | 0.01 |
| latency s | 84 (mean) | 45 | 153 | 54 |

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
- **field_errors** (1): m10~m12 n_total: pool

### eurofins_nl  (golden: DRAFT (not human-verified))
- **field_errors** (15): m43~m2 s: method; m44~m4 p: method; m47~m7 k: method; m51~m11 mg: method; m53~m13 na: method; m55~m15 si: method; m56~m16 fe: method; m57~m17 zn: method; m58~m18 mn: method; m59~m19 cu: method; m60~m20 co: method; m61~m21 b: method; m62~m22 mo: method; m63~m23 se: method; m45~m5 p: value_type

### psu_us  (golden: verified)
- **field_errors** (4): m3~m4 exchangeable_acidity: pool; m4~m5 k: pool; m5~m6 mg: pool; m6~m7 ca: pool

