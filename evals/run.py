"""Run the pipeline on the test set and score it against the golden labels.

  python -m evals.run extract --name opus55_hybrid [--mode hybrid] [--model ...] [--effort medium]
  python -m evals.run score   --name opus55_hybrid [--allow-draft]
  python -m evals.run all     --name opus55_hybrid ...          (extract + score)

Outputs go to results/<name>/:  <report_id>.json (pipeline output), metrics.json, report.md.
Golden labels: data/golden/<report_id>.golden.json (human-verified). --allow-draft falls back to
<report_id>.draft.json for reports not verified yet; the report then says so in bold.
"""
from __future__ import annotations

import argparse
import json
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from golden_format import GOLDEN_DIR, REPORTS, pdf_path  # noqa: E402
from soil_extract import ingest  # noqa: E402
from soil_extract.config import DEFAULT_EFFORT, DEFAULT_MODE, DEFAULT_MODEL, RESULTS_DIR  # noqa: E402

from evals.metrics import score  # noqa: E402

HEADLINE = ["precision", "recall", "f1", "fully_correct_of_gold", "value_accuracy", "unit_accuracy",
            "pool_accuracy", "method_accuracy", "value_type_accuracy", "provenance_page_accuracy", "rating_accuracy", "range_accuracy",
            "derived_found", "hallucination_rate", "advice_leakage", "rec_precision", "rec_recall",
            "review_catch_rate", "review_false_alarm_rate"]


def do_extract(args) -> None:
    from soil_extract.pipeline import run
    out_dir = RESULTS_DIR / args.name
    out_dir.mkdir(parents=True, exist_ok=True)
    effort = None if args.effort == "none" else args.effort

    def one(rid):
        try:
            doc = run(pdf_path(rid), args.mode, args.model, effort, fallback=not args.no_fallback)
            (out_dir / f"{rid}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            x = doc["extraction"]
            return f"{rid}: route={doc['review']['route']} m={len(doc['measurements'])} " \
                   f"r={len(doc['recommendations'])} {x['latency_ms']/1000:.0f}s ${x.get('cost_usd', 0):.3f}"
        except Exception as e:  # noqa: BLE001 - one failed report must not stop the others
            (out_dir / f"{rid}.error.txt").write_text(traceback.format_exc(), encoding="utf-8")
            return f"{rid}: FAILED {type(e).__name__}: {e}"

    with ThreadPoolExecutor(max_workers=3) as pool:
        for line in pool.map(one, args.reports):
            print(line)


def _golden(rid: str, allow_draft: bool):
    f = GOLDEN_DIR / f"{rid}.golden.json"
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8")), "verified"
    d = GOLDEN_DIR / f"{rid}.draft.json"
    if allow_draft and d.exists():
        return json.loads(d.read_text(encoding="utf-8")), "DRAFT (not human-verified)"
    return None, "missing"


def _fmt(v):
    if v is None:
        return "-"
    if isinstance(v, float):
        return f"{v:.2f}"
    return str(v)


def do_score(args) -> None:
    run_dir = RESULTS_DIR / args.name
    per, notes = {}, []
    for rid in args.reports:
        pf = run_dir / f"{rid}.json"
        if not pf.exists():
            notes.append(f"{rid}: no pipeline output")
            continue
        gold, status = _golden(rid, args.allow_draft)
        if gold is None:
            notes.append(f"{rid}: golden labels missing (verify and run tools/build_golden.py)")
            continue
        pred = json.loads(pf.read_text(encoding="utf-8"))
        src = ingest.load(pdf_path(rid))
        text = "\n".join(p.text for p in src.pages if p.text) if src.has_text_layer else None
        s = score(pred, gold, text)
        s["golden"] = status
        s["golden_drafted_by"] = gold.get("_golden", {}).get("drafted_by", "unknown")
        if s["golden_drafted_by"] == pred.get("extraction", {}).get("model"):
            s["golden"] += "; DRAFTED BY THE SAME MODEL"
        s["extraction"] = pred.get("extraction", {})
        per[rid] = s
    if not per:
        sys.exit("nothing to score: " + "; ".join(notes))

    # aggregate: micro for P/R/F1 (sum of counts), macro mean for the rest
    tot = {k: sum(s["counts"][k] for s in per.values()) for k in ("pred", "gold", "matched", "false_pos", "missed")}
    agg = {
        "precision": tot["matched"] / tot["pred"] if tot["pred"] else None,
        "recall": tot["matched"] / tot["gold"] if tot["gold"] else None,
    }
    agg["f1"] = 2 * tot["matched"] / (tot["pred"] + tot["gold"]) if tot["pred"] + tot["gold"] else None
    for k in HEADLINE:
        if k in agg:
            continue
        vals = [s[k] for s in per.values() if s[k] is not None]
        agg[k] = (sum(vals) if k == "advice_leakage" else sum(vals) / len(vals)) if vals else None
    agg["cost_usd"] = sum(s["extraction"].get("cost_usd", 0) or 0 for s in per.values())
    agg["latency_s_mean"] = sum(s["extraction"].get("latency_ms", 0) for s in per.values()) / len(per) / 1000
    summary = {"name": args.name, "counts": tot, "aggregate": agg, "per_report": per, "notes": notes}
    (run_dir / "metrics.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # markdown report
    x0 = next(iter(per.values()))["extraction"]
    L = [f"# Eval: {args.name}", "",
         f"Model `{x0.get('model')}`, mode `{x0.get('input_mode')}`, effort `{x0.get('effort')}`, "
         f"prompt `{x0.get('prompt_version')}`.", ""]
    by = sorted({s["golden_drafted_by"] for s in per.values()})
    L += [f"Golden labels drafted by `{', '.join(by)}`.", ""]
    same = [r for r, s in per.items() if "SAME MODEL" in s["golden"]]
    if same:
        L += [f"**WARNING: the golden labels for {', '.join(same)} were drafted by the model being evaluated "
              f"({x0.get('model')}). These scores are not independent.**", ""]
    drafts = [r for r, s in per.items() if not s["golden"].startswith("verified")]
    if drafts:
        L += [f"**Scored against DRAFT golden labels for {', '.join(drafts)} (not yet human-verified). "
              f"Treat these numbers as provisional.**", ""]
    L += ["| Metric | All | " + " | ".join(per) + " |", "|---|---|" + "---|" * len(per)]
    for k in HEADLINE:
        L.append(f"| {k} | {_fmt(agg[k])} | " + " | ".join(_fmt(per[r][k]) for r in per) + " |")
    L.append("| route | | " + " | ".join(per[r]["route"] or "-" for r in per) + " |")
    L.append("| counts pred/gold/matched | " + f"{tot['pred']}/{tot['gold']}/{tot['matched']} | "
             + " | ".join(f"{per[r]['counts']['pred']}/{per[r]['counts']['gold']}/{per[r]['counts']['matched']}" for r in per) + " |")
    L.append(f"| cost USD | {agg['cost_usd']:.3f} | " + " | ".join(_fmt(per[r]['extraction'].get('cost_usd')) for r in per) + " |")
    L.append(f"| latency s | {agg['latency_s_mean']:.0f} (mean) | "
             + " | ".join(f"{per[r]['extraction'].get('latency_ms', 0)/1000:.0f}" for r in per) + " |")
    L += ["", "## Report-level fields", "", "| Field | " + " | ".join(per) + " |", "|---|" + "---|" * len(per)]
    for f in next(iter(per.values()))["report_fields"]:
        L.append(f"| {f} | " + " | ".join("yes" if per[r]["report_fields"][f] else "NO" for r in per) + " |")
    L += ["", "## Errors", ""]
    for r, s in per.items():
        L.append(f"### {r}  (golden: {s['golden']})")
        for kind, items in s["errors"].items():
            if items:
                L.append(f"- **{kind}** ({len(items)}): " + "; ".join(items))
        L.append("")
    if notes:
        L += ["## Not scored", ""] + [f"- {n}" for n in notes]
    (run_dir / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[: 8 + len(HEADLINE) + 4]))
    print(f"\n-> {(run_dir / 'report.md').relative_to(ROOT)}")


def main() -> None:
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser(prog="python -m evals.run", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["extract", "score", "all"])
    ap.add_argument("--name", required=True, help="run name -> results/<name>/")
    ap.add_argument("--reports", nargs="*", default=list(REPORTS))
    ap.add_argument("--mode", default=DEFAULT_MODE, choices=["text", "image", "hybrid", "pdf"])
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--effort", default=DEFAULT_EFFORT, choices=["low", "medium", "high", "xhigh", "max", "none"])
    ap.add_argument("--no-fallback", action="store_true")
    ap.add_argument("--allow-draft", action="store_true", help="score against draft golden labels if not verified")
    args = ap.parse_args()
    if args.command in ("extract", "all"):
        do_extract(args)
    if args.command in ("score", "all"):
        do_score(args)


if __name__ == "__main__":
    main()
