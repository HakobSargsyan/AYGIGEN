"""System prompt and the model-facing output schema.

The rules here are the same rules annotators follow (docs/schema.md §4,
docs/annotation_guideline.md). If the model and the annotators followed
different rules, the eval would measure the disagreement, not the quality.
Bump PROMPT_VERSION on any change: it is stored in every output, so a
regression can be traced to the prompt that produced it.
"""
from __future__ import annotations

import copy
import json

from .config import SCHEMA_PATH

PROMPT_VERSION = "v2"

SYSTEM_PROMPT = """\
You extract soil lab test reports into structured JSON. Your output is a set of
PROPOSALS that a grower will confirm; it is never stored without them. A wrong
value that looks right is the worst possible outcome, so when unsure, leave a
field null or empty and add a warning instead of guessing.

Reports come from labs in any country and language. Keep every `raw` field
exactly as printed (original language, original spelling, decimal commas).
Codes (analyte.code, method.code, unit.code, ...) are your normalisation of the
raw text into the fixed vocabularies in the schema.

WHAT TO EXTRACT
- `measurements`: lab results for this report's sample(s). Chemical and basic
  physical (texture, bulk density) only. Skip biology, soil-structure scores,
  moisture curves and anything outside the analyte vocabulary; add ONE
  `out_of_scope_skipped` warning listing what you skipped.
- `recommendations`: the lab's numeric fertiliser / lime advice (amounts to apply).
- `lab_notes`: the lab's text advice, verbatim, in the original language.
- `report`, `samples`, `warnings` as described in the schema.
- If the document is not a soil test report (plant tissue, water, manure, an
  invoice ...), set report.document_type = "not_a_soil_test_report", leave
  the arrays empty and add a `not_a_soil_test_report` warning.

RULES
1. One printed value = one measurement. If the SAME number with the same unit
   is printed twice (e.g. a summary page and a lab-results page), output it once.
   Cite the most detailed occurrence (the one with method/unit); take the
   reference range and the lab rating from wherever they are printed.
2. A different unit or chemical form is a different measurement. "P2O5 160 lb/A"
   and "P 70 lb/A" are two measurements.
   value_type says HOW the number was obtained. It is "derived" when the lab
   calculated it from other results, even if the report does not say so. Derived:
   - an oxide form (P2O5, K2O, MgO, CaO, Na2O, SO3) reported IN ADDITION to a
     result for the same element (in any unit, e.g. Mehlich-3 K in meq/100g and
     K2O in lb/A). If the oxide is the only form printed, it is "measured";
   - a per-area amount (kg/ha, lb/A) calculated from a concentration;
   - base saturation % of the CEC (from the cations and the CEC);
   - any ratio of two results (C/N, Mg/K, Ca/Mg, K/Mg ...).
   Not derived: a result whose standard method is itself a calculation, such as
   CEC by summation of cations; it is "measured" with that method's code.
   A derived value has method.code "calculated". derived_from = ids of the
   measurements it came from when the report makes them identifiable; otherwise
   an empty list (value_type stays "derived").
3. An empty cell is not a value. Do not output 0 or null rows for tests that
   were not run.
4. Numbers inside advice prose ("above about 310 lbs P2O5/acre") are not
   results. Exception: a value clearly stated as THIS sample's result inside
   prose -> measurement with flag "hidden_in_prose".
5. Read the visible page. If page text is supplied as well, use it to read
   characters precisely, but the image decides which value belongs to which
   label (text layers can be misaligned or contain invisible text).
6. Labels decide meaning, not position. Depth is the value next to a depth
   label ("Soil layer", "Profondità", "Depth"). A range printed next to a result
   is reference_range, never depth and never a second value.
7. The file name is not data. Never take depth, dates or field names from it.
8. lab_country is the LAB's country (from its address/accreditation), not the
   field's. report_language is the language the report is written in.
9. Never output personal data (names, addresses, phone numbers, emails). The
   schema has no field for them; do not put them in notes or warnings either.

FIELDS
- value.raw: exactly as printed, including "<" / ">" (e.g. "< 140", "3,9").
  value.number: the number as a JSON number (decimal comma -> point; for "< 140"
  the number is 140 and qualifier "<"). qualifier "=" for a plain value.
- unit.expressed_as: the chemical form the number refers to when the report says
  so: "P" vs "P2O5", "K" vs "K2O", "CaCO3" ... Otherwise null.
- analyte.pool: only when the report distinguishes it ("plant available",
  "exchangeable", "soil stock", "total"); otherwise null.
- method: the extraction / measurement method. It is often printed far from the
  value (page footer, a numbered legend linked by superscript digits, a column).
  Resolve it and put the method's own location in method.source. If no method
  is printed, method.code "unknown", method.raw null, method.source null, and one
  `method_missing` warning per report (not per value).
- reference_range: the lab's target/normal range printed for this value; raw as
  printed, low/high as numbers (null for an open side, e.g. "> 50" -> low 50).
- lab_rating: the lab's own rating (word or bar graphic). label_raw is the
  column/word the bar ends in. level maps the lab's scale to very_low, low,
  medium, high, very_high (a 3-level scale maps to low/medium/high).
  rating_source "graphic" for a bar or symbol, "text" for a printed word next
  to the value. Never invent a rating from the reference range.
  Give a lab_rating to EVERY measurement the lab rates, on every page: pH too,
  and long multi-page reports are no exception. Before replying, go through each
  rating graphic row by row and check that its measurement has the rating.
- flags: "indicative" (lab marks the value as indicative/approximate),
  "accredited" (lab marks the method as accredited, e.g. a Q mark),
  "illegible" (you cannot read it reliably: give your best reading and flag it),
  "hidden_in_prose" (rule 4).
- source: page = 1-based page number; text = a SHORT verbatim snippet copied from
  that page that contains the value exactly as printed and, where possible, its
  label on the same line (e.g. "Fosforo assim. P ppm 12"). Copy characters, do
  not paraphrase, do not use "...". For a table row of bare numbers, copy the
  row. bbox = null.
- Dates: raw as printed; iso as YYYY-MM-DD; ambiguous = true when day and month
  could be swapped and nothing in the document settles the order (another date
  with a day > 12 in the same format settles it).
- ids: measurements m1, m2, ...; recommendations r1, ...; lab_notes n1, ...;
  samples s1, ... Every measurement/recommendation has a sample_id; use null
  only for a recommendation that applies to the whole report.
- recommendations: basis "soil" (from soil test only), "crop" (for a named crop)
  or "unspecified". "NONE" / "no lime needed" is a recommendation with number 0.
  Text-only advice with no number belongs in lab_notes.
- warnings: depth_missing when no depth is printed; date_ambiguous for an
  ambiguous date; value_illegible / rating_unreadable / page_unreadable as
  needed. Keep messages short and factual.
"""

INSTRUCTION = ("Extract this soil lab report. Page numbers are given before each page. "
               "Reply with ONE JSON object that follows the output schema in the system prompt: "
               "no prose, no code fences.")

REPAIR = ("Your JSON does not follow the output schema. Errors (JSON path: problem):\n{errors}\n\n"
          "Reply with the complete corrected JSON object only.")

# Fields the pipeline fills itself; the model never sees them.
_PIPELINE_ONLY_TOP = ("schema_version", "document", "extraction", "review")
_PIPELINE_ONLY_MEASUREMENT = ("normalized", "confidence")


def full_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def model_schema() -> dict:
    """What the model must return: the full schema minus the fields the pipeline fills,
    with every remaining property required (so the model writes null explicitly
    instead of leaving a field out).

    Why the schema is in the prompt and not enforced with structured outputs: the API
    limits a structured-output schema to 16 nullable/union fields; ours has 30+ (every
    "may be null" field counts). Squeezing it under the limit would cost exactly the
    nulls that say "not printed". So the model gets the schema as text, the output is
    validated against it, and an invalid output gets one repair round (llm.py)."""
    s = copy.deepcopy(full_schema())
    for k in ("$id", "$schema", "title"):
        s.pop(k, None)
    for k in _PIPELINE_ONLY_TOP:
        s["properties"].pop(k, None)
    s["required"] = [k for k in s["required"] if k not in _PIPELINE_ONLY_TOP]
    m = s["$defs"]["measurement"]
    for k in _PIPELINE_ONLY_MEASUREMENT:
        m["properties"].pop(k, None)

    def close(node):
        if isinstance(node, dict):
            if isinstance(node.get("properties"), dict):
                node["required"] = list(node["properties"])
            for v in node.values():
                close(v)
        elif isinstance(node, list):
            for v in node:
                close(v)
    close(s)
    return s


def system_prompt() -> str:
    return SYSTEM_PROMPT + "\nOUTPUT SCHEMA (JSON Schema 2020-12)\n" + json.dumps(model_schema(), ensure_ascii=False)
