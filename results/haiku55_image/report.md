# Eval: haiku55_image

Model `claude-haiku-5-5`, mode `image`, effort `medium`, prompt `v1`.

**Scored against DRAFT golden labels for psu_us (not yet human-verified). Treat these numbers as provisional.**

| Metric | All | psu_us |
|---|---|---|
| precision | 0.50 | 0.50 |
| recall | 0.50 | 0.50 |
| f1 | 0.50 | 0.50 |
| fully_correct_of_gold | 0.43 | 0.43 |
| value_accuracy | 1.00 | 1.00 |
| unit_accuracy | 0.86 | 0.86 |
| pool_accuracy | 1.00 | 1.00 |
| method_accuracy | 1.00 | 1.00 |
| provenance_page_accuracy | 1.00 | 1.00 |
| rating_accuracy | - | - |
| range_accuracy | - | - |
| derived_found | 0.00 | 0.00 |
| hallucination_rate | 0.00 | 0.00 |
| advice_leakage | 0 | 0 |
| rec_precision | 1.00 | 1.00 |
| rec_recall | 1.00 | 1.00 |
| review_catch_rate | 0.00 | 0.00 |
| review_false_alarm_rate | 0.00 | 0.00 |
| route | | auto_ok |
| counts pred/gold/matched | 14/14/7 | 14/14/7 |
| cost USD | 0.014 | 0.01 |
| latency s | 67 (mean) | 67 |

## Report-level fields

| Field | psu_us |
|---|---|
| document_type | yes |
| lab_country | yes |
| report_language | yes |
| report_date | yes |
| sampling_date | yes |
| depth | yes |

## Errors

### psu_us  (golden: DRAFT (not human-verified))
- **missed** (7): m8 K 2.8 % (derived); m9 Mg 9.2 % (derived); m10 Ca 88.0 % (derived); m11 Phosphate (P2O5) 160 lb/acre (derived); m12 Potash (K2O) 240 lb/acre (derived); m13 Magnesium (MgO) 332 lb/acre (derived); m14 Calcium (CaO) 4448 lb/acre (derived)
- **false_positives** (7): m3 Phosphate (P2O5) 160 lb/acre (measured); m9 K 2.8 % (measured); m10 Mg 9.2 % (measured); m11 Ca 88.0 % (measured); m12 Potash (K2O) 240 lb/acre (measured); m13 Magnesium (MgO) 332 lb/acre (measured); m14 Calcium (CaO) 4448 lb/acre (measured)
- **field_errors** (1): m2~m2 p: unit

