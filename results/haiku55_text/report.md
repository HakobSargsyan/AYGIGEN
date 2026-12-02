# Eval: haiku55_text

Model `claude-haiku-5-5`, mode `text`, effort `medium`, prompt `v1`.

Golden labels drafted by `claude-opus-5-5`.

**Scored against DRAFT golden labels for agri_it, psu_us (not yet human-verified). Treat these numbers as provisional.**

| Metric | All | agri_it | psu_us |
|---|---|---|---|
| precision | 0.83 | 0.91 | 0.71 |
| recall | 0.83 | 0.91 | 0.71 |
| f1 | 0.83 | 0.91 | 0.71 |
| fully_correct_of_gold | 0.73 | 0.82 | 0.64 |
| value_accuracy | 1.00 | 1.00 | 1.00 |
| unit_accuracy | 0.97 | 0.95 | 1.00 |
| pool_accuracy | 0.93 | 0.95 | 0.90 |
| method_accuracy | 1.00 | 1.00 | 1.00 |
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
| counts pred/gold/matched | 36/36/30 | 22/22/20 | 14/14/10 |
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
- **missed** (2): m9 C/N 5,4 ratio (derived); m10 Mg / K 5,4 ratio (derived)
- **false_positives** (2): m9 C/N 5,4 ratio (measured); m10 Mg / K (meq/meq) 5,4 ratio (measured)
- **field_errors** (2): m7~m7 carbonate_active: unit; m12~m12 n_total: pool

### psu_us  (golden: DRAFT (not human-verified))
- **missed** (4): m3 Phosphate (P2O5) 160 lb/acre (derived); m12 Potash (K2O) 240 lb/acre (derived); m13 Magnesium (MgO) 332 lb/acre (derived); m14 Calcium (CaO) 4448 lb/acre (derived)
- **false_positives** (4): m11 Phosphate (P2O5) 160 lb/acre (measured); m12 Potash (K2O) 240 lb/acre (measured); m13 Magnesium (MgO) 332 lb/acre (measured); m14 Calcium (CaO) 4448 lb/acre (measured)
- **field_errors** (1): m3~m4 exchangeable_acidity: pool

