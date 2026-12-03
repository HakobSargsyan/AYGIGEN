"""file -> proposals JSON:  ingest -> LLM extraction -> normalise -> checks -> route."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from . import ingest, llm
from .checks import run_checks
from .config import DEFAULT_EFFORT, DEFAULT_MODE, DEFAULT_MODEL
from .normalize import normalize
from .prompt import PROMPT_VERSION


def assemble(data: dict, src: ingest.Document) -> dict:
    """Wrap the model output with the fields only the pipeline knows."""
    doc = {
        "schema_version": "1.0",
        "document": {"file_name": src.path.name, "page_count": len(src.pages), "input_type": src.input_type},
        **{k: data[k] for k in ("report", "samples", "measurements", "recommendations", "lab_notes", "warnings")
           if k in data},
    }
    normalize(doc)
    return doc


def run(path: str | Path, mode: str = DEFAULT_MODE, model: str = DEFAULT_MODEL,
        effort: str | None = DEFAULT_EFFORT, fallback: bool = True) -> dict:
    src = ingest.load(path)
    res = llm.extract(src, mode, model, effort, fallback=fallback)
    doc = assemble(res.data, src)
    review, _ = run_checks(doc, src)
    doc["extraction"] = {
        "model": res.model, "prompt_version": PROMPT_VERSION, "input_mode": res.input_mode or mode, "effort": effort,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "latency_ms": res.latency_ms, "input_tokens": res.input_tokens, "output_tokens": res.output_tokens, "repaired": res.repaired,
        **({"cost_usd": res.cost_usd} if res.cost_usd is not None else {}),
    }
    doc["review"] = review
    return doc
