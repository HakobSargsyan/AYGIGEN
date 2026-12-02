"""Paths, models and prices. One place to change them.

Two LLM roles, each configurable here or through an environment variable (e.g. in .env):

  FEATURE_MODEL  reads every uploaded report in production -> must be cheap and fast.
  GOLDEN_MODEL   drafts the golden labels for the test set, once per report -> should be
                 the strongest model available, and never the same as FEATURE_MODEL
                 (a model graded against its own answers always looks perfect).
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
SCHEMA_PATH = ROOT / "schema" / "soil_report.schema.json"
CACHE_DIR = ROOT / "runs" / "cache"          # rendered page images (git-ignored)
RESULTS_DIR = ROOT / "results"               # committed outputs and metrics

FEATURE_MODEL = os.getenv("FEATURE_MODEL", "claude-haiku-5-5")
GOLDEN_MODEL = os.getenv("GOLDEN_MODEL", "claude-opus-5-5")
DEFAULT_MODEL = FEATURE_MODEL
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
