# Eval: haiku55_image

Model `claude-haiku-5-5`, mode `image`, effort `medium`, prompt `v1`.

Golden labels drafted by `claude-opus-5-5`.

**Scored against DRAFT golden labels for agri_it (not yet human-verified). Treat these numbers as provisional.**

| Metric | All | agri_it | psu_us |
|---|---|---|---|
| precision | 1.00 | 1.00 | 1.00 |
| recall | 1.00 | 1.00 | 1.00 |
| f1 | 1.00 | 1.00 | 1.00 |
| fully_correct_of_gold | 0.65 | 0.86 | 0.43 |
| value_accuracy | 1.00 | 1.00 | 1.00 |
| unit_accuracy | 1.00 | 1.00 | 1.00 |
| pool_accuracy | 0.94 | 0.95 | 0.93 |
| method_accuracy | 0.70 | 0.91 | 0.50 |
| value_type_accuracy | 0.70 | 0.91 | 0.50 |
| provenance_page_accuracy | 1.00 | 1.00 | 1.00 |
| rating_accuracy | 0.90 | 1.00 | 0.80 |
| range_accuracy | - | - | - |
| derived_found | 0.00 | 0.00 | 0.00 |
| hallucination_rate | 0.00 | 0.00 | 0.00 |
| advice_leakage | 0 | 0 | 0 |
| rec_precision | 1.00 | - | 1.00 |
| rec_recall | 1.00 | - | 1.00 |
| review_catch_rate | 0.00 | 0.00 | 0.00 |
| review_false_alarm_rate | 0.08 | 0.16 | 0.00 |
| route | | needs_review | auto_ok |
| counts pred/gold/matched | 36/36/36 | 22/22/22 | 14/14/14 |
| cost USD | 0.020 | 0.01 | 0.01 |
| latency s | 54 (mean) | 41 | 67 |

## Report-level fields

| Field | agri_it | psu_us |
|---|---|---|
| document_type | yes | yes |
| lab_country | yes | yes |
| report_language | yes | yes |
| report_date | yes | yes |
| sampling_date | yes | yes |
| depth | yes | yes |

## Errors

### agri_it  (golden: DRAFT (not human-verified))
- **field_errors** (3): m9~m9 c_n_ratio: method, value_type; m10~m10 mg_k_ratio: method, value_type; m12~m12 n_total: pool

### psu_us  (golden: verified)
- **field_errors** (8): m3~m3 p: method, value_type; m7~m4 exchangeable_acidity: pool; m9~m9 k_saturation: method, value_type; m10~m10 mg_saturation: method, value_type; m11~m11 ca_saturation: method, value_type; m12~m12 k: method, value_type; m13~m13 mg: method, value_type; m14~m14 ca: method, value_type

## Not scored

- eurofins_nl: no pipeline output
