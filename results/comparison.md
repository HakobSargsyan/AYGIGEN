# Phase 5: input-mode comparison (Claude Haiku 5.5, effort medium, prompt v1)

Same model and prompt; only what the model is given changes.
`text` = PDF text layer only · `image` = page images only (what a phone photo gives) · `hybrid` = each page image followed by its text layer.

Scope of this comparison: AGRI (IT) and Penn State (US). Eurofins (7 pages) was run in hybrid only, to stay inside the
API budget. Scored against golden labels **drafted by Claude Opus 5.5** (the golden model); Penn State's are human-verified, AGRI's are still a draft.

| | text | image | hybrid |
|---|---|---|---|
| **AGRI** recall / fully correct | 1.00 / 0.82 | 1.00 / 0.86 | 1.00 / 0.86 |
| **AGRI** lab ratings correct (bar graphics) | **0.00** | 1.00 | 1.00 |
| **AGRI** Cu / B (page: 1,1 / 0,5) | 1,1 / 0,5 | 1,1 / 0,5 | 1,1 / 0,5 |
| **PSU** recall / precision | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| **PSU** fully correct | 0.64 | 0.43 | 0.71 |
| **PSU** derived values found | 3/7 | 0/7 | 3/7 |
| **PSU** lab ratings correct | 0.00 | 0.80 | 0.80 |
| Measured/derived label correct (AGRI / PSU) | 0.91 / 0.71 | 0.91 / 0.50 | 0.91 / 0.71 |
| Value accuracy (matched) | 1.00 | 1.00 | 1.00 |
| Hallucinated values | 0 | 0 | 0 |
| Cost, AGRI + PSU (USD) | 0.013 | 0.021 | 0.016 |
| Latency AGRI / PSU (s) | 38 / 46 | 41 / 66 | 44 / 54 |

Hybrid on all three reports (`results/haiku55_hybrid/report.md`): Eurofins 63/63 values found, value accuracy 1.00,
recommendations 33/33, 0 hallucinations, but **no lab ratings on Eurofins** (Opus read 29); $0.06 for the three reports.

Every mode finds every value (recall 1.00). Since 2026-12-03 the metric counts a wrong measured/derived label
as a field error, not as a missed value plus an invented one; before that, these rows lowered recall and precision.

## Reading

- **Text only cannot read the lab's ratings.** All three labs print ratings only as bar graphics. Text mode returned
  no ratings at all. It also cannot work on photos or scans at all. It is the cheapest and fastest mode, but it
  loses a field the task asks for.
- **Image only reads ratings, but lost more structure on Penn State** (it found every value but marked all 7
  lab-calculated rows as `measured`, and made one pool error). Image-only is still the mode a phone photo will get, so photos need their own
  slice in the test set (none of the 3 reports is a photo; see DESIGN.md).
- **Hybrid** keeps the ratings and the text-mode accuracy, for about the same cost. It is the v1 default; image-only is
  the automatic fallback when there is no text layer.
- The AGRI text-layer misalignment (Cu/B one row off) did **not** fool any mode here; the model paired label and value
  correctly even from text alone, which a plain text-layer parser could not.
- All modes share the same coding errors: Penn State's oxide summary values marked `measured` instead of `derived`,
  Eurofins' `Em: CCL3` not mapped to CaCl2. These are prompt/vocabulary issues, not reading issues.

## Not compared (budget), and how it would be done

- **Bigger feature models** (Sonnet 5.5): same command with `--model`. Opus 5.5 is the golden model, so it is not
  scored as a feature model against its own labels. The decision rule is the release thresholds in DESIGN.md, then cost.
- **Native PDF input** (`--mode pdf`) and effort levels (`--effort low|high`).
- Repeated runs to measure variance: with 3 reports, one run per setting, differences of one or two values are noise.
