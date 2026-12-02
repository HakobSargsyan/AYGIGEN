"""Shared constants for the golden-label CSV format (see docs/annotation_guideline.md)."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GOLDEN_DIR = ROOT / "data" / "golden"
SCHEMA_PATH = ROOT / "schema" / "soil_report.schema.json"

# report_id -> PDF file name in data/reports/
REPORTS = {
    "agri_it": "AGRI Italy, Soil, 2022, A6-45cm.pdf",
    "eurofins_nl": "Eurofins-Apple-Soil-SampleN4 A6 (1).PDF",
    "psu_us": "sample-soil-test-report-for-tree-fruits.pdf",
}

MEASUREMENT_COLUMNS = [
    "id", "sample_id", "page", "alt_pages", "category",
    "analyte_raw", "analyte_code", "pool",
    "method_raw", "method_code", "method_page",
    "value_raw", "number", "qualifier",
    "unit_raw", "unit_code", "expressed_as",
    "value_type", "derived_from",
    "range_raw", "range_low", "range_high",
    "rating_label", "rating_level", "rating_source",
    "flags", "source_text", "verified", "note",
]

RECOMMENDATION_COLUMNS = [
    "id", "sample_id", "page", "basis",
    "nutrient_raw", "nutrient_code",
    "amount_raw", "number", "qualifier",
    "unit_raw", "unit_code", "expressed_as",
    "crop", "cultivar", "horizon_raw",
    "source_text", "verified", "note",
]


def pdf_path(report_id: str) -> Path:
    return ROOT / "data" / "reports" / REPORTS[report_id]


def page_count(pdf: Path) -> int:
    out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
    return int(re.search(r"^Pages:\s+(\d+)", out, re.M).group(1))


def page_text(pdf: Path, page: int) -> str:
    """Text layer of one page, layout-preserving (pdftotext -layout)."""
    return subprocess.run(
        ["pdftotext", "-f", str(page), "-l", str(page), "-layout", str(pdf), "-"],
        capture_output=True, text=True, check=True,
    ).stdout


def norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def parse_number(raw: str) -> tuple[str, float | None]:
    """'< 140' -> ('<', 140.0); '3,9' -> ('=', 3.9); 'NONE' -> ('=', None)."""
    s = raw.strip()
    m = re.match(r"^(<=|>=|<|>)?\s*([0-9]+(?:[.,][0-9]+)?)$", s)
    if not m:
        return "=", None
    return m.group(1) or "=", float(m.group(2).replace(",", "."))
