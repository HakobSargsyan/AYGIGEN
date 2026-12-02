# Eval: haiku55_text

Model `claude-haiku-5-5`, mode `text`, effort `medium`, prompt `v1`.

**Scored against DRAFT golden labels for psu_us (not yet human-verified). Treat these numbers as provisional.**

| Metric | All | psu_us |
|---|---|---|
| precision | 0.71 | 0.71 |
| recall | 0.71 | 0.71 |
| f1 | 0.71 | 0.71 |
| fully_correct_of_gold | 0.71 | 0.71 |
| value_accuracy | 1.00 | 1.00 |
| unit_accuracy | 1.00 | 1.00 |
| pool_accuracy | 1.00 | 1.00 |
| method_accuracy | 1.00 | 1.00 |
| provenance_page_accuracy | 1.00 | 1.00 |
| rating_accuracy | - | - |
| range_accuracy | - | - |
| derived_found | 0.43 | 0.43 |
| hallucination_rate | 0.00 | 0.00 |
| advice_leakage | 0 | 0 |
| rec_precision | 0.00 | 0.00 |
| rec_recall | 0.00 | 0.00 |
| review_catch_rate | 0.00 | 0.00 |
| review_false_alarm_rate | 0.00 | 0.00 |
| route | | auto_ok |
| counts pred/gold/matched | 14/14/10 | 14/14/10 |
| cost USD | 0.007 | 0.01 |
| latency s | 46 (mean) | 46 |

## Report-level fields

| Field | psu_us |
|---|---|
| document_type | yes |
| lab_country | NO |
| report_language | yes |
| report_date | yes |
| sampling_date | yes |
| depth | yes |

## Errors

### psu_us  (golden: DRAFT (not human-verified))
- **missed** (4): m11 Phosphate (P2O5) 160 lb/acre (derived); m12 Potash (K2O) 240 lb/acre (derived); m13 Magnesium (MgO) 332 lb/acre (derived); m14 Calcium (CaO) 4448 lb/acre (derived)
- **false_positives** (4): m11 Phosphate (P2O5) 160 lb/acre (measured); m12 Potash (K2O) 240 lb/acre (measured); m13 Magnesium (MgO) 332 lb/acre (measured); m14 Calcium (CaO) 4448 lb/acre (measured)

