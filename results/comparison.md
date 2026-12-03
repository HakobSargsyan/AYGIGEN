# Input-mode comparison (Claude Haiku 5.5, effort medium, prompt v2)

Same model and prompt; only what the model is given changes.
`text` = PDF text layer only · `image` = page images only (what a phone photo gives) · `hybrid` = each page image followed by its text layer.

All three reports (AGRI IT, Eurofins NL, Penn State US), scored against golden labels drafted by Claude Opus 5.5 and
**checked row by row by a person**. One run per mode. Runs: `results/haiku55_text_v2/`, `results/haiku55_image_v2/`,
`results/haiku55_hybrid_v2/` (each has `report.md` and `metrics.json`).

| | text | image | hybrid |
|---|---|---|---|
| Recall / precision | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| Fully correct (all) | 0.96 | 0.88 | 0.87 |
| Fully correct AGRI / Eurofins / PSU | 0.91 / 0.98 / 1.00 | 0.95 / 0.98 / 0.71 | 0.91 / 0.98 / 0.71 |
| Value accuracy (matched) | 1.00 | 1.00 | 1.00 |
| **Lab ratings correct** (bar graphics) | **0 of 44** | 42 of 44 (PSU 3 of 5) | **44 of 44** |
| **Recommendations found** | 37 of 37 | **33 of 37** (PSU 0 of 4) | 37 of 37 |
| Pool / method accuracy | 0.98 / 0.92 | 0.89 / 0.92 | 0.89 / 0.91 |
| AGRI Cu / B (page: 1,1 / 0,5) | 1,1 / 0,5 | 1,1 / 0,5 | 1,1 / 0,5 |
| Hallucinated values / advice leakage | 0 / 0 | 0 / 0 | 0 / 0 |
| Failed runs | Eurofins once (broken JSON after repair; a retry worked) | 0 | 0 |
| Cost, 3 reports (USD) | 0.057 | 0.056 | 0.064 |
| Latency AGRI / Eurofins / PSU (s) | 34 / 220 / 46 | 37 / 211 / 41 | 48 / 227 / 52 |

The whole re-run (three modes on three reports, plus the text retry) cost $0.18; the failed text attempt is not
in the recorded cost.

## Reading

- **Text only cannot read the lab's ratings.** All three labs print ratings only as bar graphics: 0 of 44. It also
  cannot work on photos or scans, and it was the only mode that failed (the 7-page Eurofins output was invalid JSON
  twice in a row). It loses a field the task asks for.
- **Text only classifies best.** It got Penn State's pools right ("Exchangeable Cations" is a table header) where
  both image-based modes missed them. Hybrid receives the same text, so hybrid's pool misses are a prompt issue,
  not a reading limit (candidate fix in DESIGN.md §7).
- **Image only reads most ratings, but lost structure on Penn State:** 3 of 5 ratings and none of its 4
  recommendations. Image-only is still the mode a phone photo will get, so photos need their own slice in the test
  set (none of the 3 reports is a photo; see DESIGN.md).
- **Hybrid** is the only mode with every rating and every recommendation, for about the same cost. It is the v1
  default; image-only is the automatic fallback when there is no text layer.
- The AGRI text-layer misalignment (Cu/B one row off) fooled no mode.
- All modes share the same coding errors: Eurofins' `Em: CCL3` not mapped to CaCl2 (14 rows) and Eurofins
  P-soil stock marked `derived`. These are vocabulary/prompt issues, not reading issues.
- Eurofins needed a repair round in every mode: long outputs are the main reliability and latency risk.

## Prompt v1 → v2 (hybrid)

Prompt v2 (same model and mode) adds two general rules: values the lab calculated are `derived` even when unstated,
and every rated measurement gets its rating, checked row by row. Measured before AGRI and Eurofins were verified;
the v1 run outputs are in git history.

| | v1 | v2 |
|---|---|---|
| Fully correct | 0.86 | 0.88 |
| Lab ratings correct | 0.60 (Eurofins 0/29) | **1.00** (Eurofins 29/29) |
| Derived values found | 0.48 | 1.00 |
| Measured/derived correct | 0.87 | 0.99 |
| Method accuracy | 0.80 | 0.93 |
| Pool accuracy | 0.98 | 0.89 |
| Cost, 3 reports (USD) | 0.060 | 0.043 |

Rules written after seeing these reports' errors, one run each: treat the gain as optimistic. Re-running v2 hybrid
gave fully correct 0.87 instead of 0.88 (run-to-run variation of one or two values).

## Not compared (budget), and how it would be done

- **Bigger feature models** (Sonnet 5.5): same command with `--model`. Opus 5.5 is the golden model, so it is not
  scored as a feature model against its own labels. The decision rule is the release thresholds in DESIGN.md, then cost.
- **Native PDF input** (`--mode pdf`) and effort levels (`--effort low|high`).
- Repeated runs to measure variance: with 3 reports, one run per setting, differences of one or two values are noise.
