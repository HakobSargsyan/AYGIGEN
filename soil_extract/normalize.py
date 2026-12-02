"""Deterministic unit normalisation (docs/schema.md §5). The model never converts.

Only safe conversions: same quantity, fixed factor. Per-area <-> concentration and
method <-> method are never converted, so `normalized` stays null for them.
`normalized` is always in ELEMENT form (P, K, Ca, Mg), so P2O5 values become P.
"""
from __future__ import annotations

# unit.code -> (target unit, factor)
_TO_CANONICAL = {
    "mg/kg": ("mg/kg", 1), "ppm": ("mg/kg", 1), "µg/kg": ("mg/kg", 0.001),
    "g/kg": ("mg/kg", 1000), "mg/100g": ("mg/kg", 10),
    "%": ("%", 1), "‰": ("%", 0.1),
    "cmol(+)/kg": ("cmol(+)/kg", 1), "meq/100g": ("cmol(+)/kg", 1), "mmol(+)/kg": ("cmol(+)/kg", 0.1),
    "dS/m": ("dS/m", 1), "mmhos/cm": ("dS/m", 1), "mS/cm": ("dS/m", 1),
    "pH": ("pH", 1), "ratio": ("ratio", 1), "kg/m3": ("kg/m3", 1),
    # per-area units keep their unit; only an oxide -> element factor may apply
    "kg/ha": ("kg/ha", 1), "g/ha": ("g/ha", 1), "lb/acre": ("lb/acre", 1),
}
# Fractions only make sense for mass concentrations, not for % of CEC or texture.
_MASS_UNITS = {"mg/kg", "%", "kg/ha", "g/ha", "lb/acre"}

OXIDE_TO_ELEMENT = {"P2O5": ("P", 0.4364), "K2O": ("K", 0.8301), "CaO": ("Ca", 0.7147), "MgO": ("Mg", 0.6031)}


def normalize_measurement(m: dict) -> dict | None:
    n = m["value"]["number"]
    code = m["unit"]["code"]
    if n is None or code not in _TO_CANONICAL:
        return None                                   # mmol/l, score, other ... no safe conversion
    unit, factor = _TO_CANONICAL[code]
    expressed = m["unit"].get("expressed_as")
    if expressed in OXIDE_TO_ELEMENT:
        if unit not in _MASS_UNITS:
            return None
        factor *= OXIDE_TO_ELEMENT[expressed][1]
    return {"number": round(n * factor, 6), "unit": unit}


def normalize(doc: dict) -> None:
    for m in doc.get("measurements", []):
        m["normalized"] = normalize_measurement(m)
