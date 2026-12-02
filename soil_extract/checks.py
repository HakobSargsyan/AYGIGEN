"""Deterministic backend checks (docs/schema.md §6) and routing.

Every check is cheap, repeatable and explainable. Each problem becomes an issue
{item_id, check, severity, message}. Routing:
  rejected      - not a soil test report
  needs_review  - any issue with severity "review" or "error"
  auto_ok       - no such issue (the grower still confirms every value)
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict

import jsonschema

from .ingest import Document, norm
from .prompt import full_schema

# ----------------------------------------------------------------------------- vocabulary
_MASS = {"mg/kg", "ppm", "µg/kg", "g/kg", "mg/100g", "kg/ha", "g/ha", "lb/acre", "mmol/l"}
_EXCH = {"cmol(+)/kg", "meq/100g", "mmol(+)/kg"}
_FRACTION = {"%", "‰", "g/kg"}
ALLOWED_UNITS: dict[str, set[str]] = {
    "ph": {"pH"},
    "ec": {"dS/m", "mmhos/cm", "mS/cm"},
    "cec": _EXCH, "exchangeable_acidity": _EXCH,
    "c_n_ratio": {"ratio"}, "mg_k_ratio": {"ratio"},
    "bulk_density": {"kg/m3"},
    "n_total": _FRACTION | _MASS,
}
for a in ("om", "soc", "c_inorganic", "carbonate_total", "carbonate_active"):
    ALLOWED_UNITS[a] = _FRACTION
for a in ("clay", "silt", "sand", "base_saturation", "ca_saturation", "mg_saturation", "k_saturation",
          "na_saturation", "h_saturation", "al_saturation"):
    ALLOWED_UNITS[a] = {"%"}
for a in ("p", "s", "fe", "mn", "zn", "cu", "b", "mo", "co", "se", "si", "nitrate_n"):
    ALLOWED_UNITS[a] = _MASS
for a in ("k", "ca", "mg", "na"):
    ALLOWED_UNITS[a] = _MASS | _EXCH

PLAUSIBLE = {"ph": (3.0, 10.5), "ec": (0.0, 50.0)}

_NUM = re.compile(r"^(<=|>=|<|>)?\s*([0-9]+(?:[.,][0-9]+)?)$")


def _parse(raw: str):
    m = _NUM.match(raw.strip())
    if not m:
        return None, None
    return m.group(1) or "=", float(m.group(2).replace(",", "."))


class Issues(list):
    def add(self, item_id, check, severity, message):
        self.append({"item_id": item_id, "check": check, "severity": severity, "message": message})


# ----------------------------------------------------------------------------- 1. schema
def check_schema(doc: dict, issues: Issues) -> None:
    validator = jsonschema.Draft202012Validator(full_schema())
    for e in sorted(validator.iter_errors(doc), key=lambda e: e.json_path)[:50]:
        issues.add(None, "schema", "error", f"{e.json_path}: {e.message[:200]}")


# ----------------------------------------------------------------------------- 2. grounding
def grounding_status(source: dict | None, value_raw: str | None, pages: dict[int, str]) -> tuple[str, str]:
    """Returns (status, message). status: ok | weak | fail | value_outside | unchecked.

    ok            snippet found verbatim (whitespace-insensitive) on the cited page
    weak          not verbatim, but the value and most of the snippet's words are on that page
                  (text layers can split rows differently from the visible page, e.g. AGRI)
    value_outside snippet found but the value is not inside it
    fail          value/snippet not on the cited page -> possible hallucination or wrong page
    """
    if not source:
        return "fail", "no source"
    page_txt = pages.get(source["page"])
    if page_txt is None:
        return ("unchecked", "no text layer") if not pages else ("fail", f"page {source['page']} does not exist")
    snippet = norm(source["text"])
    hay = page_txt
    if snippet and (snippet in hay or snippet.casefold() in hay.casefold()):
        if value_raw and norm(value_raw) not in snippet:
            return "value_outside", f"value '{value_raw}' is not inside its source text"
        return "ok", ""
    tokens = [t for t in snippet.split(" ") if t]
    found = sum(1 for t in tokens if t.casefold() in hay.casefold())
    value_on_page = value_raw is None or norm(value_raw) in hay or norm(value_raw).replace(" ", "") in hay.replace(" ", "")
    if tokens and value_on_page and found / len(tokens) >= 0.6:
        return "weak", f"source text not verbatim on p.{source['page']} text layer ({found}/{len(tokens)} words found)"
    return "fail", f"value/source text not found on p.{source['page']}"


def check_grounding(doc: dict, src: Document, issues: Issues) -> dict[str, str]:
    pages = {p.number: norm(p.text) for p in src.pages if p.text} if src.has_text_layer else {}
    if not pages:
        issues.add(None, "grounding", "info", "grounding not checked: no text layer (scan/photo; OCR would close this)")
    status: dict[str, str] = {}
    items = [(m["id"], m["source"], m["value"]["raw"]) for m in doc.get("measurements", [])]
    items += [(r["id"], r["source"], r["amount"]["raw"]) for r in doc.get("recommendations", [])]
    for iid, source, raw in items:
        st, msg = grounding_status(source, raw, pages)
        status[iid] = st
        if st in ("fail", "value_outside"):
            issues.add(iid, "grounding", "review", f"NOT GROUNDED: {msg}")
        elif st == "weak":
            issues.add(iid, "grounding", "review", msg)
    for m in doc.get("measurements", []):
        ms = m["method"].get("source")
        if ms and pages:
            st, msg = grounding_status(ms, None, pages)
            if st in ("fail",):
                issues.add(m["id"], "grounding", "review", f"method source: {msg}")
    for s in doc.get("samples", []):
        d = s.get("depth")
        if d and pages:
            st, msg = grounding_status(d["source"], None, pages)
            if st == "fail":
                issues.add(s["id"], "grounding", "review", f"depth source: {msg}")
    return status


# ----------------------------------------------------------------------------- 3-5
def check_vocabulary(doc: dict, issues: Issues) -> None:
    for m in doc.get("measurements", []):
        a, u = m["analyte"]["code"], m["unit"]["code"]
        if u == "other":
            issues.add(m["id"], "vocabulary", "review", f"unit not recognised: '{m['unit']['raw']}'")
        elif a in ALLOWED_UNITS and u not in ALLOWED_UNITS[a]:
            issues.add(m["id"], "vocabulary", "review", f"unit '{u}' is not valid for analyte '{a}'")
        if m["method"]["code"] == "other":
            issues.add(m["id"], "vocabulary", "info", f"method not in vocabulary: '{m['method']['raw']}'")


def check_plausibility(doc: dict, issues: Issues) -> None:
    texture = defaultdict(dict)
    for m in doc.get("measurements", []):
        n, a, u = m["value"]["number"], m["analyte"]["code"], m["unit"]["code"]
        if n is None:
            continue
        if n < 0:
            issues.add(m["id"], "plausibility", "review", f"negative value {n}")
        if a in PLAUSIBLE:
            lo, hi = PLAUSIBLE[a]
            if not lo <= n <= hi:
                issues.add(m["id"], "plausibility", "review", f"{a} = {n} outside plausible {lo}-{hi}")
        if u == "%" and n > 100:
            issues.add(m["id"], "plausibility", "review", f"{n} % is above 100")
        if a in ("sand", "silt", "clay") and u == "%" and m["value_type"] == "measured":
            texture[m["sample_id"]][a] = n
    for sid, t in texture.items():
        if len(t) == 3 and not 90 <= sum(t.values()) <= 110:
            issues.add(sid, "plausibility", "review", f"sand+silt+clay = {sum(t.values()):.1f} %, expected about 100")


def check_consistency(doc: dict, issues: Issues) -> None:
    sample_ids = {s["id"] for s in doc.get("samples", [])}
    for kind in ("samples", "measurements", "recommendations", "lab_notes"):
        dup = [k for k, c in Counter(x["id"] for x in doc.get(kind, [])).items() if c > 1]
        if dup:
            issues.add(None, "consistency", "error", f"duplicate {kind} ids: {dup}")
    m_ids = {m["id"] for m in doc.get("measurements", [])}
    seen = {}
    for m in doc.get("measurements", []):
        iid, v = m["id"], m["value"]
        if m["sample_id"] not in sample_ids:
            issues.add(iid, "consistency", "review", f"sample_id '{m['sample_id']}' does not exist")
        for ref in m["derived_from"]:
            if ref not in m_ids:
                issues.add(iid, "consistency", "review", f"derived_from '{ref}' does not exist")
        q, n = _parse(v["raw"])
        if n is not None and v["number"] is not None and abs(n - v["number"]) > 1e-9 * max(1, abs(n)):
            issues.add(iid, "consistency", "review", f"number {v['number']} does not match raw '{v['raw']}'")
        if q is not None and v["qualifier"] != q:
            issues.add(iid, "consistency", "review", f"qualifier '{v['qualifier']}' does not match raw '{v['raw']}'")
        if v["qualifier"] != "=" and v["number"] is None:
            issues.add(iid, "consistency", "review", "qualifier without a number")
        rr = m.get("reference_range")
        if rr and rr["low"] is not None and rr["high"] is not None and rr["low"] > rr["high"]:
            issues.add(iid, "consistency", "review", f"reference range low > high ({rr['raw']})")
        if "illegible" in m["flags"]:
            issues.add(iid, "model", "review", "model marked the value as illegible")
        key = (m["sample_id"], m["analyte"]["code"], m["analyte"]["pool"], m["unit"]["code"],
               m["unit"]["expressed_as"], m["value_type"], v["number"])
        if key in seen:
            issues.add(iid, "consistency", "review", f"same value as {seen[key]} (possible duplicate)")
        seen.setdefault(key, iid)
    for r in doc.get("recommendations", []):
        if r["sample_id"] is not None and r["sample_id"] not in sample_ids:
            issues.add(r["id"], "consistency", "review", f"sample_id '{r['sample_id']}' does not exist")


# ----------------------------------------------------------------------------- run all
def run_checks(doc: dict, src: Document) -> tuple[dict, dict[str, str]]:
    issues = Issues()
    if doc.get("report", {}).get("document_type") == "not_a_soil_test_report":
        issues.add(None, "model", "error", "document is not a soil test report")
        return {"route": "rejected", "issues": list(issues)}, {}
    try:
        grounding = check_grounding(doc, src, issues)
        check_vocabulary(doc, issues)
        check_plausibility(doc, issues)
        check_consistency(doc, issues)
    except (KeyError, TypeError) as e:          # malformed output; schema check below says where
        issues.add(None, "schema", "error", f"output shape broke a check: {e!r}")
        grounding = {}
    check_schema(doc, issues)
    route = "needs_review" if any(i["severity"] in ("review", "error") for i in issues) else "auto_ok"
    return {"route": route, "issues": list(issues)}, grounding
