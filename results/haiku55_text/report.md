# Eval: haiku55_text

Model `claude-haiku-5-5`, mode `text`, effort `medium`, prompt `v1`.

Golden labels drafted by `claude-opus-5-5`.

**Scored against DRAFT golden labels for agri_it (not yet human-verified). Treat these numbers as provisional.**

| Metric | All | agri_it | psu_us |
|---|---|---|---|
| precision | 1.00 | 1.00 | 1.00 |
| recall | 1.00 | 1.00 | 1.00 |
| f1 | 1.00 | 1.00 | 1.00 |
| fully_correct_of_gold | 0.73 | 0.82 | 0.64 |
| value_accuracy | 1.00 | 1.00 | 1.00 |
| unit_accuracy | 0.98 | 0.95 | 1.00 |
| pool_accuracy | 0.94 | 0.95 | 0.93 |
| method_accuracy | 0.81 | 0.91 | 0.71 |
| value_type_accuracy | 0.81 | 0.91 | 0.71 |
| provenance_page_accuracy | 1.00 | 1.00 | 1.00 |
| rating_accuracy | 0.00 | 0.00 | 0.00 |
| range_accuracy | - | - | - |
| derived_found | 0.21 | 0.00 | 0.43 |
| hallucination_rate | 0.00 | 0.00 | 0.00 |
| advice_leakage | 0 | 0 | 0 |
| rec_precision | 0.00 | - | 0.00 |
| rec_recall | 0.00 | - | 0.00 |
| review_catch_rate | 0.00 | 0.00 | 0.00 |
| review_false_alarm_rate | 0.03 | 0.06 | 0.00 |
| route | | needs_review | auto_ok |
| counts pred/gold/matched | 36/36/36 | 22/22/22 | 14/14/14 |
| cost USD | 0.013 | 0.01 | 0.01 |
| latency s | 42 (mean) | 38 | 46 |

## Report-level fields

| Field | agri_it | psu_us |
|---|---|---|
| document_type | yes | yes |
| lab_country | yes | NO |
| report_language | yes | yes |
| report_date | yes | yes |
| sampling_date | yes | yes |
| depth | yes | yes |

## Errors

### agri_it  (golden: DRAFT (not human-verified))
- **field_errors** (4): m7~m7 carbonate_active: unit; m9~m9 c_n_ratio: method, value_type; m10~m10 mg_k_ratio: method, value_type; m12~m12 n_total: pool

### psu_us  (golden: verified)
- **field_errors** (5): m3~m4 exchangeable_acidity: pool; m11~m3 p: method, value_type; m12~m12 k: method, value_type; m13~m13 mg: method, value_type; m14~m14 ca: method, value_type

## Not scored

- eurofins_nl: no pipeline output
