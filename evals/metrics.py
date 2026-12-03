"""Compare one pipeline output with its golden labels.

Matching (per sample, model sample ids mapped to golden by order):
  stage 1  exact key  (analyte.code, pool, unit.code, expressed_as, value_type)
  stage 2  relaxed    (analyte.code) with the same number
           -> the value was found, but pool / unit / expressed_as / value_type may be wrong;
              those are counted as field errors, not as misses. (A value marked "measured"
              that the lab calculated is a classification error, not a missed value plus an
              invented one.)
Within a key, predictions and golden rows are paired by closest number.

Headline numbers:
  recall            golden measurements found (either stage)
  precision         predicted measurements that match a golden one
  fully_correct     matched AND value, unit, expressed_as, pool, value_type all right
  hallucination     predicted values that match nothing AND are not printed anywhere in the document
  advice_leakage    predicted measurement that is really a golden recommendation, or vice versa
"""
from __future__ import annotations

import re
from collections import defaultdict

TOL = 0.005          # 0.5 % relative tolerance on numbers (rounding)


def _num_eq(a, b) -> bool:
    if a is None or b is None:
        return a is b
    return abs(a - b) <= TOL * max(abs(a), abs(b), 1e-9)


def value_ok(p: dict, g: dict) -> bool:
    return p["value"]["qualifier"] == g["value"]["qualifier"] and _num_eq(p["value"]["number"], g["value"]["number"])


# expressed_as matters when it says "oxide" (P2O5 = 2.29 x P). Naming the analyte's own element
# ("P" for phosphorus) and leaving it null both mean element form, so they compare as equal.
_ELEMENT = {"p": "P", "k": "K", "ca": "Ca", "mg": "Mg", "na": "Na", "s": "S", "fe": "Fe", "mn": "Mn",
            "zn": "Zn", "cu": "Cu", "b": "B", "mo": "Mo", "co": "Co", "se": "Se", "si": "Si",
            "n_total": "N", "nitrate_n": "N"}


def form(m) -> str | None:
    e = m["unit"]["expressed_as"]
    return None if e is not None and e == _ELEMENT.get(m["analyte"]["code"]) else e


def _key1(m):
    return (m["analyte"]["code"], m["analyte"]["pool"], m["unit"]["code"], form(m), m["value_type"])


def _key2(m):
    return (m["analyte"]["code"],)


def _pair(preds: list, golds: list, key, need_value: bool) -> list[tuple[dict, dict]]:
    by_key = defaultdict(list)
    for g in golds:
        by_key[key(g)].append(g)
    pairs = []
    for p in preds:
        cands = by_key.get(key(p), [])
        if need_value:
            cands = [g for g in cands if _num_eq(p["value"]["number"], g["value"]["number"])]
        if not cands:
            continue
        pn = p["value"]["number"]
        best = min(cands, key=lambda g: abs((g["value"]["number"] or 0) - (pn or 0)))
        by_key[key(p)].remove(best)
        pairs.append((p, best))
    return pairs


def match(preds: list, golds: list) -> tuple[list, list, list]:
    """Returns (pairs, unmatched_preds, unmatched_golds)."""
    pairs = _pair(preds, golds, _key1, need_value=False)
    used_p = {id(p) for p, _ in pairs}
    used_g = {id(g) for _, g in pairs}
    rest_p = [p for p in preds if id(p) not in used_p]
    rest_g = [g for g in golds if id(g) not in used_g]
    pairs2 = _pair(rest_p, rest_g, _key2, need_value=True)
    pairs += pairs2
    used_p |= {id(p) for p, _ in pairs2}
    used_g |= {id(g) for _, g in pairs2}
    return pairs, [p for p in preds if id(p) not in used_p], [g for g in golds if id(g) not in used_g]


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace(" ", " ")).strip()


def _ratio(n, d):
    return round(n / d, 4) if d else None


def score(pred: dict, gold: dict, doc_text: str | None) -> dict:
    """doc_text = whole-document text layer (None for scans/photos: hallucination then uses grounding only)."""
    # map samples by order
    smap = {p["id"]: g["id"] for p, g in zip(pred.get("samples", []), gold["samples"])}
    def by_sample(items, mapping=None):
        out = defaultdict(list)
        for x in items:
            sid = x.get("sample_id")
            out[mapping.get(sid, sid) if mapping else sid].append(x)
        return out

    pm, gm = by_sample(pred.get("measurements", []), smap), by_sample(gold["measurements"])
    pairs, fp, fn = [], [], []
    for sid in set(pm) | set(gm):
        a, b, c = match(pm.get(sid, []), gm.get(sid, []))
        pairs += a; fp += b; fn += c

    n_pred, n_gold = len(pred.get("measurements", [])), len(gold["measurements"])
    val = [value_ok(p, g) for p, g in pairs]
    unit = [p["unit"]["code"] == g["unit"]["code"] and form(p) == form(g) for p, g in pairs]
    pool = [p["analyte"]["pool"] == g["analyte"]["pool"] for p, g in pairs]
    method = [p["method"]["code"] == g["method"]["code"] for p, g in pairs]
    vtype = [p["value_type"] == g["value_type"] for p, g in pairs]
    full = [v and u and po and vt for v, u, po, vt in zip(val, unit, pool, vtype)]
    pages_ok = [p["source"]["page"] in ({g["source"]["page"]} | set(g.get("_alt_pages", []))) for p, g in pairs]
    rated = [(p, g) for p, g in pairs if g.get("lab_rating")]
    rating_ok = [bool(p.get("lab_rating")) and p["lab_rating"]["level"] == g["lab_rating"]["level"] for p, g in rated]
    ranged = [(p, g) for p, g in pairs if g.get("reference_range")]
    range_ok = [bool(p.get("reference_range")) and _num_eq(p["reference_range"]["low"], g["reference_range"]["low"])
                and _num_eq(p["reference_range"]["high"], g["reference_range"]["high"]) for p, g in ranged]
    derived = [(p, g) for p, g in pairs if g["value_type"] == "derived" and p["value_type"] == "derived"]

    # hallucination: unmatched prediction whose value is not printed anywhere
    hay = _norm(doc_text) if doc_text else None
    halluc = []
    for p in fp:
        raw = _norm(p["value"]["raw"])
        if hay is not None and raw not in hay and raw.replace(" ", "") not in hay.replace(" ", ""):
            halluc.append(p["id"])

    # advice leakage
    def leak(items, others, num_field_a, num_field_b, code_a, code_b):
        out = []
        for x in items:
            for o in others:
                if code_a(x) == code_b(o) and _num_eq(x[num_field_a]["number"], o[num_field_b]["number"]) \
                        and x[num_field_a]["number"] not in (None, 0):
                    out.append(x["id"]); break
        return out
    fn_ids = {id(g) for g in fn}
    leak_m = leak(fp, gold["recommendations"], "value", "amount",
                  lambda m: m["analyte"]["code"], lambda r: r["nutrient"]["code"])
    unmatched_gold_m = [g for g in gold["measurements"] if id(g) in fn_ids]
    leak_r = leak(pred.get("recommendations", []), unmatched_gold_m, "amount", "value",
                  lambda r: r["nutrient"]["code"], lambda m: m["analyte"]["code"])

    # recommendations
    rkey = lambda r: (r["nutrient"]["code"], (r.get("crop") or {}).get("raw", "").casefold() if r.get("crop") else "")
    gr = defaultdict(list)
    for r in gold["recommendations"]:
        gr[rkey(r)].append(r)
    r_hit = 0
    for r in pred.get("recommendations", []):
        cands = [g for g in gr.get(rkey(r), []) if _num_eq(r["amount"]["number"], g["amount"]["number"])]
        if cands:
            gr[rkey(r)].remove(cands[0]); r_hit += 1
    n_rp, n_rg = len(pred.get("recommendations", [])), len(gold["recommendations"])

    # routing quality: are the wrong predictions sent to review?
    flagged = {i["item_id"] for i in pred.get("review", {}).get("issues", []) if i["severity"] in ("review", "error")}
    wrong = [p["id"] for p in fp] + [p["id"] for (p, g), ok in zip(pairs, full) if not ok]
    right = [p["id"] for (p, g), ok in zip(pairs, full) if ok]

    # report-level fields
    pr, gr_ = pred.get("report", {}), gold["report"]
    def date_iso(d):
        return d["iso"] if d else None
    report_fields = {
        "document_type": pr.get("document_type") == gr_["document_type"],
        "lab_country": pr.get("lab_country") == gr_["lab_country"],
        "report_language": pr.get("report_language") == gr_["report_language"],
        "report_date": date_iso(pr.get("report_date")) == date_iso(gr_["report_date"]),
        "sampling_date": date_iso(pr.get("sampling_date")) == date_iso(gr_["sampling_date"]),
    }
    gdepth = gold["samples"][0].get("depth") if gold["samples"] else None
    pdepth = pred["samples"][0].get("depth") if pred.get("samples") else None
    report_fields["depth"] = (pdepth is None and gdepth is None) or (
        bool(pdepth) and bool(gdepth) and pdepth["top_cm"] == gdepth["top_cm"] and pdepth["bottom_cm"] == gdepth["bottom_cm"])

    return {
        "counts": {"pred": n_pred, "gold": n_gold, "matched": len(pairs), "false_pos": len(fp), "missed": len(fn)},
        "precision": _ratio(len(pairs), n_pred),
        "recall": _ratio(len(pairs), n_gold),
        "f1": _ratio(2 * len(pairs), n_pred + n_gold),
        "fully_correct_of_gold": _ratio(sum(full), n_gold),
        "value_accuracy": _ratio(sum(val), len(pairs)),
        "unit_accuracy": _ratio(sum(unit), len(pairs)),
        "pool_accuracy": _ratio(sum(pool), len(pairs)),
        "method_accuracy": _ratio(sum(method), len(pairs)),
        "value_type_accuracy": _ratio(sum(vtype), len(pairs)),
        "provenance_page_accuracy": _ratio(sum(pages_ok), len(pairs)),
        "rating_accuracy": _ratio(sum(rating_ok), len(rated)),
        "range_accuracy": _ratio(sum(range_ok), len(ranged)),
        "derived_found": _ratio(len(derived), sum(1 for g in gold["measurements"] if g["value_type"] == "derived")),
        "hallucination_rate": _ratio(len(halluc), n_pred) if hay is not None else None,
        "advice_leakage": len(leak_m) + len(leak_r),
        "rec_precision": _ratio(r_hit, n_rp), "rec_recall": _ratio(r_hit, n_rg),
        "report_fields": report_fields,
        "route": pred.get("review", {}).get("route"),
        "review_catch_rate": _ratio(sum(1 for i in wrong if i in flagged), len(wrong)),
        "review_false_alarm_rate": _ratio(sum(1 for i in right if i in flagged), len(right)),
        "errors": {
            "missed": [f"{g['id']} {g['analyte']['raw']} {g['value']['raw']} {g['unit']['code']} ({g['value_type']})" for g in fn],
            "false_positives": [f"{p['id']} {p['analyte']['raw']} {p['value']['raw']} {p['unit']['code']} ({p['value_type']})" for p in fp],
            "hallucinated": halluc,
            "field_errors": [f"{p['id']}~{g['id']} {g['analyte']['code']}: "
                             + ", ".join(k for k, ok in (("value", v), ("unit", u), ("pool", po), ("method", me),
                                                         ("value_type", vt)) if not ok)
                             for (p, g), v, u, po, me, vt in zip(pairs, val, unit, pool, method, vtype)
                             if not (v and u and po and me and vt)],
            "advice_leakage": leak_m + leak_r,
        },
    }
