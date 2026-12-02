"""Build golden JSON from the human-verified annotation CSVs.

  data/golden/<id>/{report.json, measurements.csv, recommendations.csv}
      -> data/golden/<id>.golden.json

Refuses to build while any row (or report.json) is not verified by a person.
Validates against schema/soil_report.schema.json and runs the grounding check
(source text present on the cited page's text layer). Grounding misses are
WARNINGS here: the text layer can differ from the visible page (AGRI Cu/B),
and the image is the truth.

Usage:  python tools/build_golden.py [report_id ...] [--draft]
  --draft  build even with unverified rows; writes <id>.draft.json instead
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from golden_format import (  # noqa: E402
    GOLDEN_DIR, REPORTS, SCHEMA_PATH, norm_ws, page_text, parse_number, pdf_path,
)


def num(s: str) -> float | int | None:
    s = s.strip()
    if s == "":
        return None
    v = float(s.replace(",", "."))
    return int(v) if v.is_integer() else v


def opt(s: str) -> str | None:
    s = s.strip()
    return s or None


def split_list(s: str) -> list[str]:
    return [x.strip() for x in s.split(";") if x.strip()]


def src(page: str, text: str) -> dict:
    return {"page": int(page), "text": text.strip(), "bbox": None}


def build_measurement(r: dict, errors: list[str]) -> dict:
    rid = r["id"]
    for col in ("id", "page", "analyte_raw", "analyte_code", "value_raw", "unit_code", "value_type", "source_text"):
        if not r[col].strip():
            errors.append(f"{rid}: empty required column '{col}'")
    q, parsed = parse_number(r["value_raw"]) if r["value_raw"].strip() else ("=", None)
    number = num(r["number"])
    if number is not None and parsed is not None and abs(number - parsed) > 1e-9:
        errors.append(f"{rid}: number {number} does not match value_raw '{r['value_raw']}'")
    if r["qualifier"].strip() and parsed is not None and q != r["qualifier"].strip():
        errors.append(f"{rid}: qualifier '{r['qualifier']}' does not match value_raw '{r['value_raw']}'")
    rating = None
    if r["rating_level"].strip():
        rating = {"label_raw": opt(r["rating_label"]), "level": r["rating_level"].strip(),
                  "rating_source": r["rating_source"].strip() or "graphic"}
    rng = None
    if r["range_raw"].strip():
        rng = {"raw": r["range_raw"].strip(), "low": num(r["range_low"]), "high": num(r["range_high"])}
    m = {
        "id": rid,
        "sample_id": r["sample_id"].strip() or "s1",
        "category": r["category"].strip(),
        "analyte": {"raw": r["analyte_raw"].strip(), "code": r["analyte_code"].strip(), "pool": opt(r["pool"])},
        "method": {
            "raw": opt(r["method_raw"]),
            "code": r["method_code"].strip() or "unknown",
            "source": src(r["method_page"], r["method_raw"]) if r["method_raw"].strip() and r["method_page"].strip() else None,
        },
        "value": {"raw": r["value_raw"].strip(), "number": number, "qualifier": r["qualifier"].strip() or "="},
        "unit": {"raw": opt(r["unit_raw"]), "code": r["unit_code"].strip(), "expressed_as": opt(r["expressed_as"])},
        "value_type": r["value_type"].strip(),
        "derived_from": split_list(r["derived_from"]),
        "reference_range": rng,
        "lab_rating": rating,
        "flags": split_list(r["flags"]),
        "source": src(r["page"], r["source_text"]),
    }
    if r["alt_pages"].strip():
        m["_alt_pages"] = [int(p) for p in split_list(r["alt_pages"])]
    return m


def build_recommendation(r: dict, errors: list[str]) -> dict:
    rid = r["id"]
    for col in ("id", "page", "nutrient_raw", "nutrient_code", "amount_raw", "source_text"):
        if not r[col].strip():
            errors.append(f"{rid}: empty required column '{col}'")
    unit = None
    if r["unit_code"].strip():
        unit = {"raw": opt(r["unit_raw"]), "code": r["unit_code"].strip(), "expressed_as": opt(r["expressed_as"])}
    crop = {"raw": r["crop"].strip(), "cultivar": opt(r["cultivar"])} if r["crop"].strip() else None
    return {
        "id": rid,
        "sample_id": opt(r["sample_id"]) or "s1",
        "basis": r["basis"].strip() or "unspecified",
        "nutrient": {"raw": r["nutrient_raw"].strip(), "code": r["nutrient_code"].strip()},
        "amount": {"raw": r["amount_raw"].strip(), "number": num(r["number"]), "qualifier": r["qualifier"].strip() or "="},
        "unit": unit,
        "crop": crop,
        "horizon_raw": opt(r["horizon_raw"]),
        "source": src(r["page"], r["source_text"]),
    }


def grounding(doc: dict, pdf: Path) -> list[str]:
    cache: dict[int, str] = {}

    def on_page(page: int, text: str) -> bool:
        if page not in cache:
            cache[page] = norm_ws(page_text(pdf, page))
        return norm_ws(text) in cache[page]

    misses = []
    items = [("measurement", m["id"], m["source"], m["value"]["raw"]) for m in doc["measurements"]]
    items += [("method", m["id"], m["method"]["source"], None) for m in doc["measurements"] if m["method"]["source"]]
    items += [("recommendation", r["id"], r["source"], r["amount"]["raw"]) for r in doc["recommendations"]]
    for kind, iid, s, value_raw in items:
        if not on_page(s["page"], s["text"]):
            misses.append(f"{kind} {iid}: source text not found on p.{s['page']} text layer: '{s['text']}'")
        elif value_raw and norm_ws(value_raw) not in norm_ws(s["text"]):
            misses.append(f"{kind} {iid}: value '{value_raw}' not inside its source text")
    return misses


def build(rid: str, draft: bool) -> bool:
    d = GOLDEN_DIR / rid
    errors: list[str] = []
    meta = json.loads((d / "report.json").read_text(encoding="utf-8"))
    mrows = list(csv.DictReader((d / "measurements.csv").open(encoding="utf-8")))
    rrows = list(csv.DictReader((d / "recommendations.csv").open(encoding="utf-8")))

    unverified = [r["id"] for r in mrows + rrows if r["verified"].strip().lower() not in ("y", "yes")]
    if not meta.get("verified"):
        unverified.append("report.json")
    if unverified and not draft:
        print(f"{rid}: NOT BUILT - {len(unverified)} unverified item(s): {', '.join(unverified[:12])}"
              f"{' ...' if len(unverified) > 12 else ''}")
        return False

    doc = {
        "schema_version": "1.0",
        "document": meta["document"],
        "report": meta["report"],
        "samples": meta["samples"],
        "measurements": [build_measurement(r, errors) for r in mrows],
        "recommendations": [build_recommendation(r, errors) for r in rrows],
        "lab_notes": meta.get("lab_notes", []),
        "warnings": meta.get("warnings", []),
    }
    ids = [x["id"] for x in doc["measurements"]]
    if len(ids) != len(set(ids)):
        errors.append("duplicate measurement ids")
    for m in doc["measurements"]:
        for ref in m["derived_from"]:
            if ref not in ids:
                errors.append(f"{m['id']}: derived_from '{ref}' does not exist")

    # Schema validation on a copy without golden-only keys
    import jsonschema  # noqa: PLC0415
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    clean = json.loads(json.dumps(doc))
    for m in clean["measurements"]:
        m.pop("_alt_pages", None)
    for e in jsonschema.Draft202012Validator(schema).iter_errors(clean):
        errors.append(f"schema: {e.json_path}: {e.message}")

    misses = grounding(doc, pdf_path(rid))

    status = "DRAFT" if unverified else "OK"
    print(f"{rid}: {status}  measurements={len(doc['measurements'])} recommendations={len(doc['recommendations'])} "
          f"errors={len(errors)} grounding_warnings={len(misses)}"
          + (f" unverified={len(unverified)}" if unverified else ""))
    for e in errors:
        print("  ERROR  ", e)
    for w in misses:
        print("  WARN   ", w)
    if errors:
        return False
    out = GOLDEN_DIR / f"{rid}.{'draft' if unverified else 'golden'}.json"
    doc["_golden"] = {"verified_by_human": not unverified, "drafted_by": meta.get("_drafted_by", "unknown"),
                      "grounding_warnings": misses}
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"  -> {out.relative_to(GOLDEN_DIR.parent.parent)}")
    return True


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reports", nargs="*", default=list(REPORTS))
    ap.add_argument("--draft", action="store_true")
    args = ap.parse_args()
    ok = all([build(r, args.draft) for r in args.reports])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
