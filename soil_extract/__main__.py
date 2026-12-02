"""CLI:  python -m soil_extract REPORT [-o OUT.json] [--mode hybrid] [--model ...] [--effort medium]

Reads a soil lab report (PDF or photo) and writes the proposals JSON
(schema/soil_report.schema.json), including the review route and issues.
Needs ANTHROPIC_API_KEY (environment or a .env file in the project root).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

from .config import DEFAULT_EFFORT, DEFAULT_MODE, DEFAULT_MODEL, ROOT
from .llm import ExtractionError


def main() -> None:
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser(prog="python -m soil_extract", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report", help="PDF or image (png/jpg/webp)")
    ap.add_argument("-o", "--out", help="output JSON path (default: print to stdout)")
    ap.add_argument("--mode", default=DEFAULT_MODE, choices=["text", "image", "hybrid", "pdf"])
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--effort", default=DEFAULT_EFFORT, choices=["low", "medium", "high", "xhigh", "max", "none"],
                    help="'none' sends no effort (model default)")
    ap.add_argument("--no-fallback", action="store_true", help="disable the server-side refusal fallback")
    args = ap.parse_args()

    from .pipeline import run   # imported late so --help works without the SDK configured
    try:
        doc = run(args.report, args.mode, args.model, None if args.effort == "none" else args.effort,
                  fallback=not args.no_fallback)
    except ExtractionError as e:
        sys.exit(f"extraction failed: {e}")
    text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    r, x = doc["review"], doc["extraction"]
    counts = {s: sum(1 for i in r["issues"] if i["severity"] == s) for s in ("error", "review", "info")}
    print(f"{Path(args.report).name}: route={r['route']} measurements={len(doc.get('measurements', []))} "
          f"recommendations={len(doc.get('recommendations', []))} issues={counts} "
          f"model={x['model']} {x['latency_ms']/1000:.1f}s ${x.get('cost_usd', 0):.4f}", file=sys.stderr)


if __name__ == "__main__":
    main()
