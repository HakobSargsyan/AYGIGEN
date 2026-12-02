# Eval: haiku55_hybrid

Model `claude-haiku-5-5`, mode `hybrid`, effort `medium`, prompt `v1`.

Golden labels drafted by `claude-opus-5-5`.

**Scored against DRAFT golden labels for agri_it, eurofins_nl, psu_us (not yet human-verified). Treat these numbers as provisional.**

| Metric | All | agri_it | eurofins_nl | psu_us |
|---|---|---|---|---|
| precision | 0.94 | 0.91 | 1.00 | 0.71 |
| recall | 0.94 | 0.91 | 1.00 | 0.71 |
| f1 | 0.94 | 0.91 | 1.00 | 0.71 |
| fully_correct_of_gold | 0.86 | 0.86 | 1.00 | 0.71 |
| value_accuracy | 1.00 | 1.00 | 1.00 | 1.00 |
| unit_accuracy | 1.00 | 1.00 | 1.00 | 1.00 |
| pool_accuracy | 0.98 | 0.95 | 1.00 | 1.00 |
| method_accuracy | 0.93 | 1.00 | 0.78 | 1.00 |
| provenance_page_accuracy | 1.00 | 1.00 | 1.00 | 1.00 |
| rating_accuracy | 0.33 | 1.00 | 0.00 | 0.00 |
| range_accuracy | 1.00 | - | 1.00 | - |
| derived_found | 0.48 | 0.00 | 1.00 | 0.43 |
| hallucination_rate | 0.00 | 0.00 | 0.00 | 0.00 |
| advice_leakage | 0 | 0 | 0 | 0 |
| rec_precision | 0.99 | - | 0.97 | 1.00 |
| rec_recall | 1.00 | - | 1.00 | 1.00 |
| review_catch_rate | 0.00 | 0.00 | - | 0.00 |
| review_false_alarm_rate | 0.06 | 0.16 | 0.02 | 0.00 |
| route | | needs_review | needs_review | auto_ok |
| counts pred/gold/matched | 99/99/93 | 22/22/20 | 63/63/63 | 14/14/10 |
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
- **missed** (2): m9 C/N 5,4 ratio (derived); m10 Mg / K 5,4 ratio (derived)
- **false_positives** (2): m6 C/N 5,4 ratio (measured); m7 Mg / K 5,4 ratio (measured)
- **field_errors** (1): m12~m12 n_total: pool

### eurofins_nl  (golden: DRAFT (not human-verified))
- **field_errors** (14): m2~m2 s: method; m4~m4 p: method; m7~m7 k: method; m11~m11 mg: method; m13~m13 na: method; m15~m15 si: method; m16~m16 fe: method; m17~m17 zn: method; m18~m18 mn: method; m19~m19 cu: method; m20~m20 co: method; m21~m21 b: method; m22~m22 mo: method; m23~m23 se: method

### psu_us  (golden: DRAFT (not human-verified))
- **missed** (4): m3 Phosphate (P2O5) 160 lb/acre (derived); m12 Potash (K2O) 240 lb/acre (derived); m13 Magnesium (MgO) 332 lb/acre (derived); m14 Calcium (CaO) 4448 lb/acre (derived)
- **false_positives** (4): m11 Phosphate (P2O5) 160 lb/acre (measured); m12 Potash (K2O) 240 lb/acre (measured); m13 Magnesium (MgO) 332 lb/acre (measured); m14 Calcium (CaO) 4448 lb/acre (measured)

