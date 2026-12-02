# Eval: haiku55_image

Model `claude-haiku-5-5`, mode `image`, effort `medium`, prompt `v1`.

Golden labels drafted by `claude-opus-5-5`.

**Scored against DRAFT golden labels for agri_it, psu_us (not yet human-verified). Treat these numbers as provisional.**

| Metric | All | agri_it | psu_us |
|---|---|---|---|
| precision | 0.75 | 0.91 | 0.50 |
| recall | 0.75 | 0.91 | 0.50 |
| f1 | 0.75 | 0.91 | 0.50 |
| fully_correct_of_gold | 0.65 | 0.86 | 0.43 |
| value_accuracy | 1.00 | 1.00 | 1.00 |
| unit_accuracy | 1.00 | 1.00 | 1.00 |
| pool_accuracy | 0.90 | 0.95 | 0.86 |
| method_accuracy | 1.00 | 1.00 | 1.00 |
| provenance_page_accuracy | 1.00 | 1.00 | 1.00 |
| rating_accuracy | 0.50 | 1.00 | 0.00 |
| range_accuracy | - | - | - |
| derived_found | 0.00 | 0.00 | 0.00 |
| hallucination_rate | 0.00 | 0.00 | 0.00 |
| advice_leakage | 0 | 0 | 0 |
| rec_precision | 1.00 | - | 1.00 |
| rec_recall | 1.00 | - | 1.00 |
| review_catch_rate | 0.00 | 0.00 | 0.00 |
| review_false_alarm_rate | 0.08 | 0.16 | 0.00 |
| route | | needs_review | auto_ok |
| counts pred/gold/matched | 36/36/27 | 22/22/20 | 14/14/7 |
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
- **missed** (2): m9 C/N 5,4 ratio (derived); m10 Mg / K 5,4 ratio (derived)
- **false_positives** (2): m9 C/N 5,4 ratio (measured); m10 Mg / K (meq/meq) 5,4 ratio (measured)
- **field_errors** (1): m12~m12 n_total: pool

### psu_us  (golden: DRAFT (not human-verified))
- **missed** (7): m3 Phosphate (P2O5) 160 lb/acre (derived); m9 % Saturation of the CEC K 2.8 % (derived); m10 % Saturation of the CEC Mg 9.2 % (derived); m11 % Saturation of the CEC Ca 88.0 % (derived); m12 Potash (K2O) 240 lb/acre (derived); m13 Magnesium (MgO) 332 lb/acre (derived); m14 Calcium (CaO) 4448 lb/acre (derived)
- **false_positives** (7): m3 Phosphate (P2O5) 160 lb/acre (measured); m9 K 2.8 % (measured); m10 Mg 9.2 % (measured); m11 Ca 88.0 % (measured); m12 Potash (K2O) 240 lb/acre (measured); m13 Magnesium (MgO) 332 lb/acre (measured); m14 Calcium (CaO) 4448 lb/acre (measured)
- **field_errors** (1): m7~m4 exchangeable_acidity: pool

