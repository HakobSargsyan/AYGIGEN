# Phase 5: input-mode comparison (Claude Haiku 5.5, effort medium, prompt v1)

Same model and prompt; only what the model is given changes.
`text` = PDF text layer only · `image` = page images only (what a phone photo gives) · `hybrid` = each page image followed by its text layer.

Scope of this comparison: AGRI (IT) and Penn State (US). Eurofins (7 pages) was run in hybrid only, to stay inside the
API budget (~$0.17 in total for the whole project). Penn State is scored against **draft** golden labels (not yet
human-verified); AGRI has no golden file yet, so it is checked by hand against the page image for the fields where
the modes differ (lower table: Cu, B and the 12 rating bars).

| | text | image | hybrid |
|---|---|---|---|
| **PSU** recall / precision | 0.71 / 0.71 | 0.50 / 0.50 | 0.71 / 0.71 |
| **PSU** fully correct (of golden) | 0.71 | 0.43 | 0.64 |
| **PSU** value accuracy (matched) | 1.00 | 1.00 | 1.00 |
| **PSU** derived values found | 3/7 | 0/7 | 3/7 |
| **PSU** lab ratings read (bar graphics) | **0** | 4 | 4 |
| **AGRI** Cu / B (image: 1,1 / 0,5) | 1,1 / 0,5 | 1,1 / 0,5 | 1,1 / 0,5 |
| **AGRI** lab ratings read (bars, 12 printed; B is on a boundary) | **0** | 12 | 11 (B: "unreadable") |
| Hallucinated values | 0 | 0 | 0 |
| Cost, AGRI + PSU (USD) | 0.013 | 0.021 | 0.016 |
| Latency AGRI / PSU (s) | 38 / 46 | 41 / 66 | 44 / 54 |

Hybrid on all three reports (`results/haiku55_hybrid/report.md`): Eurofins 63/63 values found, value accuracy 1.00,
recommendations 34/34, 0 hallucinations; $0.06 for the three reports.

## Reading

- **Text only cannot read the lab's ratings.** All three labs print ratings only as bar graphics. Text mode returned
  no ratings at all. It also cannot work on photos or scans at all. It is the cheapest and fastest mode, but it
  loses a field the task asks for. (Rating counts are not scored yet: the golden ratings are filled during
  human verification.)
- **Image only reads ratings, but lost more structure on Penn State** (missed the derived saturation % row and the
  oxide summary rows; one unit error). Image-only is still the mode a phone photo will get, so photos need their own
  slice in the test set (none of the 3 reports is a photo; see DESIGN.md).
- **Hybrid** keeps the ratings and the text-mode accuracy, for about the same cost. It is the v1 default; image-only is
  the automatic fallback when there is no text layer.
- The AGRI text-layer misalignment (Cu/B one row off) did **not** fool any mode here; the model paired label and value
  correctly even from text alone. The prefill parser could not.
- All modes share the same coding errors: Penn State's oxide summary values marked `measured` instead of `derived`,
  Eurofins' `Em: CCL3` not mapped to CaCl2. These are prompt/vocabulary issues, not reading issues.

## Not compared (budget), and how it would be done

- **Bigger models** (Sonnet 5.5, Opus 5.5): same command with `--model`. Expected to fix the coding errors above; the
  decision rule is the release thresholds in DESIGN.md, then cost.
- **Native PDF input** (`--mode pdf`) and effort levels (`--effort low|high`).
- Repeated runs to measure variance: with 3 reports, one run per setting, differences of one or two values are noise.
