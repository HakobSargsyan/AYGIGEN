"""Draft golden labels with the GOLDEN_MODEL. One logic for every report, any lab, no parser.

  python tools/make_golden.py                 # all reports in golden_format.REPORTS
  python tools/make_golden.py psu_us new_lab  # only these
  python tools/make_golden.py --model claude-opus-5-5 --force

For each report:
  1. run the extraction pipeline with GOLDEN_MODEL (default claude-opus-5-5, see soil_extract/config.py)
  2. keep its raw output:        data/golden/<id>/model_output.json
  3. write the review sheets:    data/golden/<id>/measurements.csv, recommendations.csv, report.json
  4. list what to check first:   data/golden/<id>/review_first.txt  (rows the pipeline's own checks flagged)
  5. build the draft labels:     data/golden/<id>.draft.json

A person then reviews the sheets against the visible page (docs/annotation_guideline.md), writes
verified=y, and runs build_golden.py to get <id>.golden.json. The draft is usable for scoring right
away (evals --allow-draft), and the eval report says it is not human-verified.

Sheets a person has already verified are never overwritten unless --force is given.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from golden_format import GOLDEN_DIR, MEASUREMENT_COLUMNS, RECOMMENDATION_COLUMNS, REPORTS, pdf_path  # noqa: E402
from soil_extract.config import DEFAULT_EFFORT, DEFAULT_MODE, FEATURE_MODEL, GOLDEN_MODEL  # noqa: E402


def _s(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def measurement_row(m: dict) -> dict:
    meth, rng, rat = m["method"], m.get("reference_range"), m.get("lab_rating")
    return {
        "id": m["id"], "sample_id": m["sample_id"], "page": m["source"]["page"], "alt_pages": "",
        "category": m["category"], "analyte_raw": m["analyte"]["raw"], "analyte_code": m["analyte"]["code"],
        "pool": _s(m["analyte"]["pool"]),
        "method_raw": _s(meth["raw"]), "method_code": meth["code"],
        "method_page": _s(meth["source"]["page"]) if meth.get("source") else "",
        "value_raw": m["value"]["raw"], "number": _s(m["value"]["number"]), "qualifier": m["value"]["qualifier"],
        "unit_raw": _s(m["unit"]["raw"]), "unit_code": m["unit"]["code"], "expressed_as": _s(m["unit"]["expressed_as"]),
        "value_type": m["value_type"], "derived_from": ";".join(m["derived_from"]),
        "range_raw": rng["raw"] if rng else "", "range_low": _s(rng["low"]) if rng else "",
        "range_high": _s(rng["high"]) if rng else "",
        "rating_label": _s(rat["label_raw"]) if rat else "", "rating_level": rat["level"] if rat else "",
        "rating_source": rat["rating_source"] if rat else "",
        "flags": ";".join(m["flags"]), "source_text": m["source"]["text"], "verified": "", "note": "",
    }


def recommendation_row(r: dict) -> dict:
    u, c = r.get("unit"), r.get("crop")
    return {
        "id": r["id"], "sample_id": _s(r["sample_id"]), "page": r["source"]["page"], "basis": r["basis"],
        "nutrient_raw": r["nutrient"]["raw"], "nutrient_code": r["nutrient"]["code"],
        "amount_raw": r["amount"]["raw"], "number": _s(r["amount"]["number"]), "qualifier": r["amount"]["qualifier"],
        "unit_raw": _s(u["raw"]) if u else "", "unit_code": u["code"] if u else "",
        "expressed_as": _s(u["expressed_as"]) if u else "",
        "crop": c["raw"] if c else "", "cultivar": _s(c["cultivar"]) if c else "",
        "horizon_raw": _s(r.get("horizon_raw")), "source_text": r["source"]["text"], "verified": "", "note": "",
    }


def human_verified(d: Path) -> bool:
    """True if a person has started verifying these sheets (any y, or report.json verified)."""
    for name in ("measurements.csv", "recommendations.csv"):
        f = d / name
        if f.exists():
            with f.open(encoding="utf-8") as fh:
                if any(r.get("verified", "").strip() for r in csv.DictReader(fh)):
                    return True
    rj = d / "report.json"
    return rj.exists() and json.loads(rj.read_text(encoding="utf-8")).get("verified") is True


def write_sheets(rid: str, doc: dict) -> Path:
    d = GOLDEN_DIR / rid
    d.mkdir(parents=True, exist_ok=True)
    model = doc.get("extraction", {}).get("model", "unknown")
    (d / "model_output.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for name, cols, rows in (("measurements.csv", MEASUREMENT_COLUMNS, [measurement_row(m) for m in doc["measurements"]]),
                             ("recommendations.csv", RECOMMENDATION_COLUMNS,
                              [recommendation_row(r) for r in doc["recommendations"]])):
        with (d / name).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
    report = {
        "verified": False,
        "_drafted_by": model,
        "document": doc["document"], "report": doc["report"], "samples": doc["samples"],
        "lab_notes": doc.get("lab_notes", []), "warnings": doc.get("warnings", []),
        "_notes": [f"Drafted by {model}. Check every row against the visible page before writing verified=y. "
                   "Do not evaluate this same model against these labels."],
    }
    (d / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    flagged = [i for i in doc.get("review", {}).get("issues", []) if i["severity"] != "info"]
    lines = [f"Draft labels for {rid}, made by {model}. A person must check every row against the PAGE.",
             f"measurements: {len(doc['measurements'])}  recommendations: {len(doc['recommendations'])}", "",
             f"Check these first ({len(flagged)}): the pipeline's own checks flagged them.",
             *[f"  {i['item_id'] or 'document'}: {i['check']} - {i['message']}" for i in flagged], "",
             "Then: lab ratings (read from bar graphics), measured vs derived, method codes, and any value",
             "the model may have missed (compare the page with measurements.csv row by row)."]
    (d / "review_first.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return d


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reports", nargs="*", default=list(REPORTS))
    ap.add_argument("--model", default=GOLDEN_MODEL, help=f"golden model (default {GOLDEN_MODEL})")
    ap.add_argument("--effort", default=DEFAULT_EFFORT)
    ap.add_argument("--force", action="store_true", help="overwrite sheets a person already started verifying")
    args = ap.parse_args()
    if args.model == FEATURE_MODEL:
        print(f"WARNING: golden model = feature model ({args.model}); the eval of the feature would grade "
              "the model against its own answers.")

    from concurrent.futures import ThreadPoolExecutor

    import build_golden
    from soil_extract.pipeline import run

    todo = []
    for rid in args.reports:
        if human_verified(GOLDEN_DIR / rid) and not args.force:
            print(f"{rid}: skipped, a person has started verifying these sheets (use --force to overwrite)")
        else:
            todo.append(rid)

    def one(rid):
        try:
            doc = run(pdf_path(rid), DEFAULT_MODE, args.model, args.effort)
            write_sheets(rid, doc)
            x = doc["extraction"]
            return rid, f"{len(doc['measurements'])} measurements, {len(doc['recommendations'])} recommendations " \
                        f"by {x['model']}, {x['latency_ms'] / 1000:.0f}s ${x.get('cost_usd', 0):.3f}"
        except Exception as e:  # noqa: BLE001 - one failed report must not stop the others
            return rid, f"FAILED {type(e).__name__}: {e}"

    with ThreadPoolExecutor(max_workers=3) as pool:
        for rid, msg in pool.map(one, todo):
            print(f"{rid}: {msg}")
            if not msg.startswith("FAILED"):
                build_golden.build(rid, draft=True)


if __name__ == "__main__":
    main()
