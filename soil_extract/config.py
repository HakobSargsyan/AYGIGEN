"""Paths, model list and prices. One place to change them."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "schema" / "soil_report.schema.json"
CACHE_DIR = ROOT / "runs" / "cache"          # rendered page images (git-ignored)
RESULTS_DIR = ROOT / "results"               # committed outputs and metrics

DEFAULT_MODEL = "claude-opus-5-5"
DEFAULT_MODE = "hybrid"                       # text | image | hybrid | pdf
DEFAULT_EFFORT = "medium"
RENDER_DPI = 150                              # enough for small table print; the API downsizes larger images anyway

# USD per 1M tokens (input, output). Anthropic list prices, 2026-10.
PRICES = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-fable-5-1": (10.00, 50.00),
}


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> float | None:
    if model not in PRICES:
        return None
    pin, pout = PRICES[model]
    return round(input_tokens / 1e6 * pin + output_tokens / 1e6 * pout, 5)
