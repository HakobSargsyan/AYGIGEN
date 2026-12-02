"""Pre-fill golden-label CSVs from the PDF text layer.

Plain regex/table parsing only. NO LLM. The output is a DRAFT: every row has
verified="" and must be checked by a person against the page IMAGE
(docs/annotation_guideline.md). Ratings are printed as bar graphics, so they are
left empty for the annotator.

Usage:  python tools/prefill_golden.py [--force]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from golden_format import (  # noqa: E402
    GOLDEN_DIR, MEASUREMENT_COLUMNS, RECOMMENDATION_COLUMNS, REPORTS,
    norm_ws, page_count, page_text, parse_number, pdf_path,
)

SPLIT = re.compile(r"\s{2,}")
VALUE_TOKEN = re.compile(r"^(<=|>=|<|>)?\s?\d[\d.,]*$")


def num_str(x: float | None) -> str:
    if x is None:
        return ""
    return str(int(x)) if float(x).is_integer() else repr(x)


def parse_range(raw: str) -> tuple[str, str]:
    raw = raw.strip()
    m = re.match(r"^([\d.,]+)\s*-\s*([\d.,]+)$", raw)
    if m:
        return m.group(1).replace(",", "."), m.group(2).replace(",", ".")
    m = re.match(r"^(>|>=)\s*([\d.,]+)$", raw)
    if m:
        return m.group(2).replace(",", "."), ""
    m = re.match(r"^(<|<=)\s*([\d.,]+)$", raw)
    if m:
        return "", m.group(2).replace(",", ".")
    return "", ""


def unit_code(raw: str, analyte: str) -> tuple[str, str]:
    """Map a printed unit to (unit_code, expressed_as). Unknown -> ('other', '')."""
    r = raw.strip()
    if r == "":
        if analyte == "ph":
            return "pH", ""
        if analyte.endswith("_ratio"):
            return "ratio", ""
        return "other", ""
    fixed = {
        "%": ("%", ""), "‰": ("‰", ""), "ppm": ("ppm", ""), "dS/m": ("dS/m", ""),
        "mmol+/kg": ("mmol(+)/kg", ""), "meq/100g": ("meq/100g", ""), "meq /100 g": ("meq/100g", ""),
        "lb/A": ("lb/acre", ""), "kg/ha": ("kg/ha", ""), "kg/m": ("kg/m3", ""),
        "meq/meq": ("ratio", ""), "mmhos/cm": ("mmhos/cm", ""),
    }
    if r in fixed:
        return fixed[r]
    m = re.match(r"^(kg|g) ([A-Z][a-z]?)/ha$", r)
    if m:
        return f"{m.group(1)}/ha", m.group(2)
    m = re.match(r"^(mg|µg) ([A-Z][a-z]?)/kg$", r)
    if m:
        return f"{m.group(1)}/kg", m.group(2)
    m = re.match(r"^mg ([A-Za-z0-9]+)/100 g$", r)
    if m:
        return "mg/100g", m.group(1)
    m = re.match(r"^mmol ([A-Z][a-z]?)/l$", r)
    if m:
        return "mmol/l", m.group(1)
    return "other", ""


def blank_m(**kw) -> dict:
    row = {c: "" for c in MEASUREMENT_COLUMNS}
    row.update(sample_id="s1", qualifier="=")
    row.update({k: ("" if v is None else str(v)) for k, v in kw.items()})
    return row


def blank_r(**kw) -> dict:
    row = {c: "" for c in RECOMMENDATION_COLUMNS}
    row.update(sample_id="s1", qualifier="=")
    row.update({k: ("" if v is None else str(v)) for k, v in kw.items()})
    return row


def set_value(row: dict, value_raw: str) -> None:
    q, n = parse_number(value_raw)
    row["value_raw"] = value_raw.strip()
    row["qualifier"] = q
    row["number"] = num_str(n)


def date_field(raw: str | None, order: str, ambiguous: bool) -> dict | None:
    if not raw:
        return None
    a, b, y = re.split(r"[/\-.]", raw)
    d, m = (a, b) if order == "DMY" else (b, a)
    return {"raw": raw, "iso": f"{y}-{int(m):02d}-{int(d):02d}", "ambiguous": ambiguous}


def find(pattern: str, text: str, flags=0) -> re.Match | None:
    return re.search(pattern, text, flags)


# --------------------------------------------------------------------------- AGRI (IT)

AGRI_METHODS = {
    "texture": "Tessitura Bouyoucous",
    "ph": "pH- Acqua 1:2",
    "ec": "Salinità 1:2 dS/m",
    "carb_tot": "CO₃-Calcare Totale Gasvolumetrico (De Astis % CaCO₃)",
    "carb_act": "Calcare attivo (Druineau %)",
    "om": "Sostanza Organica Met.Walkey Black",
    "n": "Azoto Totale Kjeldhal",
    "p": "Fosforo assim. colorim Olsen",
    "bacl": "Potassio-Calcio -Magnesio Sodio scam. Ext Cl.Bario Assorbimento Atomico",
    "b": "Boro assim. Azometina H",
    "dtpa": "Ferro-Manganese-Zinco -Rame Met. Lindsay e Norwell",
}

# (label regex as printed, analyte, pool, category, method key, method_code, value_type, expressed_as)
AGRI_SPEC = [
    (r"Sabbia %", "sand", "", "physical", "texture", "hydrometer", "measured", ""),
    (r"Limo %", "silt", "", "physical", "texture", "hydrometer", "measured", ""),
    (r"Argilla %", "clay", "", "physical", "texture", "hydrometer", "measured", ""),
    (r"pH \(Acqua\) :", "ph", "", "chemical", "ph", "water_1_2", "measured", ""),
    (r"Salinità dS/m :", "ec", "", "chemical", "ec", "water_1_2", "measured", ""),
    (r"Calcare Totale % :", "carbonate_total", "total", "chemical", "carb_tot", "calcimeter", "measured", "CaCO3"),
    (r"Calcare attivo % :", "carbonate_active", "", "chemical", "carb_act", "druineau", "measured", "CaCO3"),
    (r"C\.S\.C\. \(meq /100 g\) :", "cec", "", "chemical", None, "unknown", "measured", ""),
    (r"C/N\s+:", "c_n_ratio", "", "chemical", None, "calculated", "derived", ""),
    (r"Mg / K \(meq/meq \) :", "mg_k_ratio", "", "chemical", None, "calculated", "derived", ""),
    (r"Sostanza Organica %", "om", "", "chemical", "om", "walkley_black", "measured", ""),
    (r"Azoto Totale\s+‰", "n_total", "total", "chemical", "n", "kjeldahl", "measured", "N"),
    (r"Fosforo assim\. P ppm", "p", "available", "chemical", "p", "olsen", "measured", "P"),
    (r"Potassio sc\.\s+K ppm", "k", "exchangeable", "chemical", "bacl", "barium_chloride", "measured", "K"),
    (r"Calcio sc\.\s+Ca ppm", "ca", "exchangeable", "chemical", "bacl", "barium_chloride", "measured", "Ca"),
    (r"Magnesio sc\. Mg ppm", "mg", "exchangeable", "chemical", "bacl", "barium_chloride", "measured", "Mg"),
    (r"Sodio sc\.\s+Na ppm", "na", "exchangeable", "chemical", "bacl", "barium_chloride", "measured", "Na"),
    (r"Ferro ass\.\s+Fe ppm", "fe", "available", "chemical", "dtpa", "dtpa", "measured", "Fe"),
    (r"Manganese ass\.Mn ppm", "mn", "available", "chemical", "dtpa", "dtpa", "measured", "Mn"),
    (r"Zinco ass\.\s+Zn ppm", "zn", "available", "chemical", "dtpa", "dtpa", "measured", "Zn"),
    (r"Rame ass\.\s+Cu ppm", "cu", "available", "chemical", "dtpa", "dtpa", "measured", "Cu"),
    (r"Boro ass\.\s+B ppm", "b", "available", "chemical", "b", "azomethine_h", "measured", "B"),
]


def agri(pdf: Path, log: list[str]):
    t = page_text(pdf, 1)
    rows = []
    for i, (label, code, pool, cat, mkey, mcode, vtype, expr) in enumerate(AGRI_SPEC, 1):
        lab = find(label, t)
        unit_raw = ""
        um = re.search(r"(%|‰|ppm|dS/m|meq /100 g|meq/meq)", label.replace("\\", ""))
        if um:
            unit_raw = um.group(1)
        ucode, _ = unit_code(unit_raw, code)
        row = blank_m(
            id=f"m{i}", page=1, category=cat, analyte_code=code, pool=pool,
            method_raw=AGRI_METHODS.get(mkey, "") if mkey else "", method_code=mcode,
            method_page=1 if mkey else "", unit_raw=unit_raw, unit_code=ucode,
            expressed_as=expr, value_type=vtype,
        )
        if not lab:
            row["note"] = "PREFILL: label not found in text layer"
            log.append(f"m{i} {code}: label not found")
            rows.append(row)
            continue
        row["analyte_raw"] = norm_ws(re.sub(r"\s*(%|‰|ppm|dS/m|:|\(meq /100 g\)|\(meq/meq \)).*$", "", lab.group(0))) or norm_ws(lab.group(0))
        mv = re.match(r"[ \t]*:?[ \t]*((?:<|>)?\s?\d[\d,.]*)", t[lab.end():])
        if mv:
            set_value(row, mv.group(1))
            row["source_text"] = norm_ws(lab.group(0) + " " + mv.group(1))
        else:
            row["note"] = ("PREFILL: no value on the label's line in the text layer "
                           "(known AGRI misalignment) - read it from the IMAGE")
            log.append(f"m{i} {code}: no value on label line -> fill from image")
        rows.append(row)

    # Hidden line check (survey F1)
    if re.search(r"EDRC\s+10/02/2022 Tumasyan\s+8,24", t):
        log.append("hidden text-layer line 'EDRC 10/02/2022 Tumasyan 8,24 8 4' ignored (not visible on page)")

    report = {
        "verified": False,
        "document": {"file_name": pdf.name, "page_count": page_count(pdf), "input_type": "pdf_text"},
        "report": {
            "document_type": "soil_test_report",
            "lab_name": (find(r"AGRI 2000 ITALIA srl", t) or [None])[0],
            "lab_country": "IT",
            "report_language": "it",
            "report_id": None,
            "report_date": None,
            "sampling_date": date_field((find(r"Data Prelievo:\s+(\S+)", t) or [None, None])[1], "DMY", False),
            "received_date": date_field((find(r"Data Arrivo Laboratorio:\s+(\S+)", t) or [None, None])[1], "DMY", False),
        },
        "samples": [{
            "id": "s1",
            "lab_sample_ref": (find(r"IT\d{5}", t) or [None])[0],
            "field_name": (find(r"Parcella Prelievo:\s+(\S+)", t) or [None, None])[1],
            "depth": None,
            "sampling_date": date_field((find(r"Data Prelievo:\s+(\S+)", t) or [None, None])[1], "DMY", False),
            "source": {"page": 1, "text": norm_ws((find(r"Parcella Prelievo:\s+\S+", t) or [""])[0]) or "?"},
        }],
        "_notes": [
            "report_date left null: the report prints test start/end dates, not an issue date. Decide.",
            "DD/MM proven by 14/02/2022 and 28/02/2022 in the same document -> ambiguous=false.",
            "Depth: not printed (the file name's '45cm' is not data).",
        ],
    }
    return rows, [], report


# --------------------------------------------------------------------------- Eurofins (NL)

EUR_ELEMENTS = "N|S|P|K|Ca|Mg|Na|Si|Fe|Zn|Mn|Cu|Co|B|Mo|Se"
EUR_FIXED = {
    "Total N stock": ("n_total", "stock", "chemical"),
    "Total nitrogen stock": ("n_total", "stock", "chemical"),
    "Total S stock": ("s", "stock", "chemical"),
    "Total sulphur stock": ("s", "stock", "chemical"),
    "C/N ratio": ("c_n_ratio", "", "chemical"),
    "Acidity (pH)": ("ph", "", "chemical"),
    "C-organic": ("soc", "", "chemical"),
    "C-inorganic": ("c_inorganic", "", "chemical"),
    "Organic matter": ("om", "", "chemical"),
    "Carbonate lime": ("carbonate_total", "", "chemical"),
    "Clay (<2 µm)": ("clay", "", "physical"),
    "Silt (2-50 µm)": ("silt", "", "physical"),
    "Sand (>50 µm)": ("sand", "", "physical"),
    "Cation Exch. Cap.(CEC)": ("cec", "", "chemical"),
    "Cation Exchange Cap.(CEC)": ("cec", "", "chemical"),
    "CEC-saturation": ("base_saturation", "", "chemical"),
    "Bulk density": ("bulk_density", "", "physical"),
}
for el in ("Ca", "Mg", "K", "Na", "H", "Al"):
    EUR_FIXED[f"{el}-saturation"] = (f"{el.lower()}_saturation", "", "chemical")

EUR_METHOD = {"Em: CCL3": "cacl2_0_01m", "Em: CCL3 (Gw NEN 15923-1)": "cacl2_0_01m",
              "Em: NIRS": "nirs", "PAL1: Gw NEN 5793": "p_al"}


def eur_name(name: str):
    """Return (analyte, pool, category, rest_of_name_as_unit) or None if out of scope."""
    for key in sorted(EUR_FIXED, key=len, reverse=True):
        if name.startswith(key):
            return (*EUR_FIXED[key], name[len(key):].strip())
    m = re.match(rf"^({EUR_ELEMENTS})-(plant available|soil stock)(.*)$", name)
    if m:
        pool = "available" if m.group(2) == "plant available" else "stock"
        return m.group(1).lower(), pool, "chemical", m.group(3).strip()
    return None


def eurofins(pdf: Path, log: list[str]):
    pages = {p: page_text(pdf, p) for p in range(1, page_count(pdf) + 1)}

    # ---- p.7: lab analyses (measured)
    p7_rows = []
    t7 = pages[7]
    body = t7.split("Method", 1)[1].split("The values stated", 1)[0]
    for line in body.splitlines():
        toks = [x for x in SPLIT.split(line.strip()) if x]
        while toks and toks[0] in ("Results", "analyses", "Result", "Unit", "Method", "RvA"):
            toks = toks[1:]
        if len(toks) < 2 or not VALUE_TOKEN.match(toks[1]):
            continue
        hit = eur_name(toks[0])
        if not hit:
            log.append(f"p7 skipped (out of v1 vocabulary): {norm_ws(line)}")
            continue
        code, pool, cat, _ = hit
        rest = toks[2:]
        flags = []
        if rest and rest[0] == "ind)":
            flags.append("indicative")
            rest = rest[1:]
        if rest and rest[-1] == "Q":
            flags.append("accredited")
            rest = rest[:-1]
        method = next((x for x in rest if re.match(r"^(Em|PAL1):", x)), "")
        unit_raw = next((x for x in rest if x != method), "")
        ucode, expr = unit_code(unit_raw, code)
        row = blank_m(page=7, category=cat, analyte_raw=toks[0], analyte_code=code, pool=pool,
                      method_raw=method, method_code=EUR_METHOD.get(method, "other" if method else "unknown"),
                      method_page=7 if method else "", unit_raw=unit_raw, unit_code=ucode,
                      expressed_as=expr, value_type="measured", flags=";".join(flags),
                      source_text=norm_ws(" ".join([toks[0], toks[1]] + (["ind)"] if "indicative" in flags else []) + ([unit_raw] if unit_raw else []))))
        set_value(row, toks[1])
        if unit_raw == "kg/m":
            row["note"] = "PREFILL: unit printed as kg/m with superscript 3 on the line above -> kg/m3"
        p7_rows.append(row)

    # ---- p.1: results page (calculated from p.7, per the p.7 footnote)
    p1_rows = []
    t1 = pages[1]
    body = t1.split("Results", 1)[1].split("This report has been released", 1)[0]
    for line in body.splitlines():
        toks = [x for x in SPLIT.split(line.strip()) if x]
        while toks and toks[0] in ("Chemical", "Physical", "Biological"):
            toks = toks[1:]
        vi = next((i for i, x in enumerate(toks) if i > 0 and VALUE_TOKEN.match(x)), None)
        if vi is None:
            continue
        hit = eur_name(toks[0])
        if not hit:
            log.append(f"p1 skipped (out of v1 vocabulary): {norm_ws(line)}")
            continue
        code, pool, cat, name_rest = hit
        name = toks[0][: len(toks[0]) - len(name_rest)].strip() if name_rest else toks[0]
        unit_raw = toks[1] if vi == 2 else name_rest
        ucode, expr = unit_code(unit_raw, code)
        rng = toks[vi + 1] if len(toks) > vi + 1 else ""
        lo, hi = parse_range(rng)
        row = blank_m(page=1, category=cat, analyte_raw=name, analyte_code=code, pool=pool,
                      unit_raw=unit_raw, unit_code=ucode, expressed_as=expr,
                      range_raw=rng, range_low=lo, range_high=hi,
                      source_text=norm_ws(" ".join(toks[: vi + 1])))
        set_value(row, toks[vi])
        p1_rows.append(row)

    # ---- merge duplicates, link derived values
    rows = []
    for i, r in enumerate(p7_rows, 1):
        r["id"] = f"m{i}"
        rows.append(r)
    n = len(rows)
    for r in p1_rows:
        twin = next((x for x in p7_rows if x["analyte_code"] == r["analyte_code"] and x["pool"] == r["pool"]
                     and x["unit_code"] == r["unit_code"] and x["number"] == r["number"]), None)
        if twin:
            twin["alt_pages"] = "1"
            twin["range_raw"], twin["range_low"], twin["range_high"] = r["range_raw"], r["range_low"], r["range_high"]
            twin["note"] = (twin["note"] + " | " if twin["note"] else "") + "same value also on p.1 (range + rating there)"
            continue
        n += 1
        r["id"] = f"m{n}"
        r["value_type"] = "derived"
        r["method_code"] = "calculated"
        src = [x["id"] for x in p7_rows if x["analyte_code"] == r["analyte_code"] and x["pool"] == r["pool"]]
        r["derived_from"] = ";".join(src)
        if not src:
            r["note"] = "calculated by the lab (p.7 note); source values not identifiable"
        rows.append(r)

    # ---- recommendations p.2 (soil based) and p.3 (crop based)
    NUT = {"Phosphate (P2O5)": ("p", "P2O5"), "Potassium (K2O)": ("k", "K2O"), "Calcium (CaO)": ("ca", "CaO"),
           "Magnesium (MgO)": ("mg", "MgO"), "Lime (nw)": ("lime", ""), "Effective OM": ("organic_matter", ""),
           "Nitrogen (N)": ("n", "N"), "Sulphate (SO3)": ("s", "SO3"), "Sodium (Na2O)": ("na", "Na2O"),
           "Zinc (Zn)": ("zn", "Zn"), "Manganese (Mn)": ("mn", "Mn"), "Copper (Cu)": ("cu", "Cu"), "Boron (B)": ("b", "B")}
    recs = []
    for line in pages[2].split("Recommend.", 1)[1].splitlines():
        toks = [x for x in SPLIT.split(line.strip()) if x]
        if len(toks) >= 3 and toks[0] in NUT and VALUE_TOKEN.match(toks[1]):
            code, expr = NUT[toks[0]]
            r = blank_r(page=2, basis="soil", nutrient_raw=toks[0], nutrient_code=code, unit_raw=toks[2],
                        unit_code="kg/ha", expressed_as=expr, source_text=norm_ws(" ".join(toks[:3])))
            q, v = parse_number(toks[1])
            r.update(amount_raw=toks[1], number=num_str(v), qualifier=q)
            recs.append(r)
    nutrient = None
    crops = ("Apple", "Cherries", "Walnut")
    for line in pages[3].split("Recommendation", 1)[1].split("Crop based recommendation", 1)[0].splitlines():
        toks = [x for x in SPLIT.split(line.strip()) if x]
        if toks and toks[0] == "in kg/ha":
            toks = toks[1:]
        if not toks:
            continue
        if toks[0] in NUT:
            nutrient, toks = toks[0], toks[1:]
            head = nutrient
        else:
            head = ""
        if not toks or nutrient is None:
            continue
        code, expr = NUT[nutrient]
        if toks[0] == "-":
            r = blank_r(page=3, basis="crop", nutrient_raw=nutrient, nutrient_code=code, amount_raw=" ".join(toks[1:]),
                        unit_raw="", unit_code="", source_text=norm_ws(" ".join([head] + toks)))
            r["number"] = ""
            recs.append(r)
            continue
        crop = toks[0] if toks[0] in crops else ""
        val = toks[-1] if VALUE_TOKEN.match(toks[-1]) else ""
        cultivar = toks[1] if crop and len(toks) >= 3 and val else (toks[1] if crop and len(toks) == 2 and not val else "")
        if not val:
            log.append(f"p3 empty recommendation skipped: {nutrient} / {crop} {cultivar}".rstrip())
            continue
        q, v = parse_number(val)
        recs.append(blank_r(page=3, basis="crop", nutrient_raw=nutrient, nutrient_code=code, amount_raw=val,
                            number=num_str(v), qualifier=q, unit_raw="kg/ha", unit_code="kg/ha", expressed_as=expr,
                            crop=crop, cultivar=cultivar,
                            source_text=norm_ws(" ".join(([head] if head else []) + toks))))
    for i, r in enumerate(recs, 1):
        r["id"] = f"r{i}"

    log.append("p2 soil-structure scores (crumbling, slaking, wind erosion), moisture retention and "
               "biology rows: out of v1 scope, not parsed")
    log.append("p4 prose 'P-supplying capacity is 15': out of v1 vocabulary, not a row")
    t6 = pages[6]
    depth = find(r"Soil layer:\s+(\d+)\s*-\s*(\d+)\s*cm", t6)
    report = {
        "verified": False,
        "document": {"file_name": pdf.name, "page_count": len(pages), "input_type": "pdf_text"},
        "report": {
            "document_type": "soil_test_report",
            "lab_name": "Eurofins Agro" if find(r"Eurofins Agro", t1) else None,
            "lab_country": "NL",
            "report_language": "en",
            "report_id": (find(r"(\d{6}/\d{9})", t1) or [None, None])[1],
            "report_date": date_field((find(r"\d{6}/\d{9}\s+(\d{2}-\d{2}-\d{4})\s+(\d{2}-\d{2}-\d{4})", t1) or [None, None, None])[2], "DMY", False),
            "sampling_date": date_field((find(r"\d{6}/\d{9}\s+(\d{2}-\d{2}-\d{4})", t1) or [None, None])[1], "DMY", False),
            "received_date": date_field((find(r"received and was processed on (\d{2}-\d{2}-\d{4})", norm_ws(t7)) or [None, None])[1], "DMY", False),
        },
        "samples": [{
            "id": "s1",
            "lab_sample_ref": (find(r"Sample N4: A6", t1) or [None])[0],
            "field_name": "A6" if find(r"Sample N4: A6", t1) else None,
            "depth": {"raw": f"{depth.group(1)} - {depth.group(2)} cm", "top_cm": int(depth.group(1)),
                      "bottom_cm": int(depth.group(2)),
                      "source": {"page": 6, "text": norm_ws(depth.group(0))}} if depth else None,
            "sampling_date": date_field((find(r"\d{6}/\d{9}\s+(\d{2}-\d{2}-\d{4})", t1) or [None, None])[1], "DMY", False),
            "source": {"page": 1, "text": "Sample N4: A6"},
        }],
        "_notes": [
            "DD-MM proven by 13-11-2024 -> ambiguous=false.",
            "field_name 'A6' is read from 'Sample N4: A6'. Confirm that A6 is the field/block and N4 the sample number.",
            "Depth is client-supplied according to p.6.",
        ],
    }
    return rows, recs, report


# --------------------------------------------------------------------------- Penn State (US)

def psu(pdf: Path, log: list[str]):
    t = page_text(pdf, 1)
    nt = norm_ws(t)
    legend = find(r"Test Methods: [^\n]+", t)
    legend_txt = norm_ws(legend.group(0)) if legend else ""
    table = find(r"^\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*$", t, re.M)
    rows = []
    if not table:
        log.append("lab results row not found")
    else:
        v = table.groups()
        src = norm_ws(table.group(0))
        cols = [  # (analyte_raw, code, pool, unit_raw, unit_code, expressed_as, method_raw, method_code, value_type, derived_from)
            ("pH", "ph", "", "", "pH", "", "1:1 soil:water pH", "water_1_1", "measured", ""),
            ("P", "p", "", "lb/A", "lb/acre", "P", "Mehlich 3 (ICP)", "mehlich3", "measured", ""),
            ("Acidity", "exchangeable_acidity", "", "meq/100g", "meq/100g", "", "Mehlich Buffer pH", "mehlich_buffer", "measured", ""),
            ("K", "k", "exchangeable", "meq/100g", "meq/100g", "", "Mehlich 3 (ICP)", "mehlich3", "measured", ""),
            ("Mg", "mg", "exchangeable", "meq/100g", "meq/100g", "", "Mehlich 3 (ICP)", "mehlich3", "measured", ""),
            ("Ca", "ca", "exchangeable", "meq/100g", "meq/100g", "", "Mehlich 3 (ICP)", "mehlich3", "measured", ""),
            ("CEC", "cec", "", "meq/100g", "meq/100g", "", "Summation of Cations", "summation_of_cations", "measured", ""),
            ("K", "k_saturation", "", "%", "%", "", "", "calculated", "derived", "m4;m7"),
            ("Mg", "mg_saturation", "", "%", "%", "", "", "calculated", "derived", "m5;m7"),
            ("Ca", "ca_saturation", "", "%", "%", "", "", "calculated", "derived", "m6;m7"),
        ]
        for i, (raw, code, pool, ur, uc, ex, mr, mc, vt, df) in enumerate(cols):
            r = blank_m(id=f"m{i + 1}", page=1, category="chemical", analyte_raw=raw, analyte_code=code, pool=pool,
                        method_raw=mr, method_code=mc, method_page=1 if mr else "", unit_raw=ur, unit_code=uc,
                        expressed_as=ex, value_type=vt, derived_from=df, source_text=src)
            set_value(r, v[i])
            rows.append(r)
        rows[0]["note"] = "pH 7.0 also in the summary (rating bar there)"
        for r in rows[7:]:
            r["note"] = "'% Saturation of the CEC' column header"
    # summary (derived oxide lb/A values; ratings are bar graphics -> annotator)
    summary = [
        (r"Phosphate\s+\(P2O5\)\s+(\d+)\s+lb/A", "Phosphate (P2O5)", "p", "P2O5", "m2"),
        (r"Potash\s+\(K2O\)\s+(\d+)\s+lb/A", "Potash (K2O)", "k", "K2O", "m4"),
        (r"Magnesium\s+\(MgO\)\s+(\d+)\s+lb/A", "Magnesium (MgO)", "mg", "MgO", "m5"),
        (r"Calcium\s+\(CaO\)\s+(\d+)\s+lb/A", "Calcium (CaO)", "ca", "CaO", "m6"),
    ]
    for pat, raw, code, ex, src_id in summary:
        m = find(pat, t)
        if not m:
            log.append(f"summary row not found: {raw}")
            continue
        r = blank_m(id=f"m{len(rows) + 1}", page=1, category="chemical", analyte_raw=raw, analyte_code=code,
                    method_code="calculated", unit_raw="lb/A", unit_code="lb/acre", expressed_as=ex,
                    value_type="derived", derived_from=src_id, source_text=norm_ws(m.group(0)))
        set_value(r, m.group(1))
        rows.append(r)

    crop = (find(r"RECOMMENDATIONS FOR:\s+(\S+)", t) or [None, None])[1]
    recs = []
    for pat, raw, code, ex in [
        (r"Limestone:\s+(NONE|[\d.]+\s*\S*)", "Limestone", "lime", ""),
        (r"Magnesium \(Mg\):\s+(NONE|[\d.]+\s*lb/A)", "Magnesium (Mg)", "mg", "Mg"),
        (r"Phosphate \(P2O5\):\s+(NONE|[\d.]+\s*lb/A)", "Phosphate (P2O5)", "p", "P2O5"),
        (r"Potash \(K2O\):\s+(NONE|[\d.]+\s*lb/A)", "Potash (K2O)", "k", "K2O"),
    ]:
        m = find(pat, t)
        if not m:
            log.append(f"recommendation not found: {raw}")
            continue
        amt = m.group(1)
        num = re.match(r"[\d.]+", amt)
        has_unit = "lb/A" in amt
        recs.append(blank_r(id=f"r{len(recs) + 1}", page=1, basis="crop", nutrient_raw=raw, nutrient_code=code,
                            amount_raw=amt, number="0" if amt == "NONE" else (num.group(0) if num else ""),
                            unit_raw="lb/A" if has_unit else "", unit_code="lb/acre" if has_unit else "",
                            expressed_as=ex if has_unit else "", crop=crop or "", source_text=norm_ws(m.group(0)),
                            note="NONE = apply nothing -> number 0" if amt == "NONE" else ""))

    head = find(r"(\d{2}/\d{2}/\d{4})\s+(S\d{2}-\d{5})\s+(\d+)\s+(\w+)\s+(\d+)\s+(.+?)\s*$", t, re.M)
    date_raw = head.group(1) if head else None
    report = {
        "verified": False,
        "document": {"file_name": pdf.name, "page_count": page_count(pdf), "input_type": "pdf_text"},
        "report": {
            "document_type": "soil_test_report",
            "lab_name": "Agricultural Analytical Services Laboratory, The Pennsylvania State University"
                        if "Agricultural Analytical Services" in nt else None,
            "lab_country": "US",
            "report_language": "en",
            "report_id": head.group(2) if head else None,
            "report_date": date_field(date_raw, "MDY", True),
            "sampling_date": None,
            "received_date": None,
        },
        "samples": [{
            "id": "s1",
            "lab_sample_ref": head.group(2) if head else None,
            "field_name": head.group(6) if head else None,
            "depth": None,
            "sampling_date": None,
            "source": {"page": 1, "text": norm_ws(head.group(0)) if head else "?"},
        }],
        "_notes": [
            "Date 06/11/2014: US lab, read as MM/DD, but nothing in the document proves it -> ambiguous=true.",
            "lab_name: the lab name is in the page header; check it is visible text, not only a logo.",
            f"Method legend used for methods: {legend_txt}",
        ],
    }
    return rows, recs, report


PARSERS = {"agri_it": agri, "eurofins_nl": eurofins, "psu_us": psu}


def write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true", help="overwrite existing (possibly hand-edited!) files")
    ap.add_argument("reports", nargs="*", default=list(REPORTS))
    args = ap.parse_args()
    for rid in args.reports:
        out = GOLDEN_DIR / rid
        if (out / "measurements.csv").exists() and not args.force:
            print(f"{rid}: exists, skipped (use --force to overwrite hand edits)")
            continue
        out.mkdir(parents=True, exist_ok=True)
        log: list[str] = []
        rows, recs, report = PARSERS[rid](pdf_path(rid), log)
        write_csv(out / "measurements.csv", MEASUREMENT_COLUMNS, rows)
        write_csv(out / "recommendations.csv", RECOMMENDATION_COLUMNS, recs)
        (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        header = [f"Pre-fill log for {rid} (plain parser, no LLM). Check every row against the page IMAGE.",
                  f"measurements: {len(rows)}  recommendations: {len(recs)}", ""]
        (out / "prefill_log.txt").write_text("\n".join(header + log) + "\n", encoding="utf-8")
        print(f"{rid}: {len(rows)} measurements, {len(recs)} recommendations, {len(log)} log lines -> {out}")


if __name__ == "__main__":
    main()
