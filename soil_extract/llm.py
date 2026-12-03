"""One Claude call: report pages in, schema-shaped JSON out.

The output schema is given in the system prompt (see prompt.model_schema for why it is
not enforced with structured outputs). The reply is parsed and validated against that
schema; if it is invalid, the model gets ONE repair round with the exact errors.
Whatever remains invalid after that is caught by the schema check and routed to review.
"""
from __future__ import annotations

import base64
import json
import time
from dataclasses import dataclass

import anthropic
import jsonschema

from .config import cost_usd
from .ingest import Document
from .prompt import INSTRUCTION, REPAIR, model_schema, system_prompt

MAX_TOKENS = 64000          # long reports (Eurofins: ~100 values) need room; streaming avoids HTTP timeouts
FALLBACK_BETA = "server-side-fallback-2026-07-01"
# Models that accept the server-side refusal fallback ("default" form). Haiku has none.
FALLBACK_MODELS = {"claude-opus-5-5", "claude-sonnet-5-5", "claude-fable-5-1"}


class ExtractionError(RuntimeError):
    pass


@dataclass
class LLMResult:
    data: dict
    model: str                  # model that actually answered (differs if a fallback ran)
    latency_ms: int
    input_tokens: int
    output_tokens: int
    cost_usd: float | None
    stop_reason: str
    repaired: bool = False           # True if the first reply was invalid and a repair round ran
    input_mode: str = ""             # mode actually used (hybrid/text fall back to image without a text layer)


def _b64(path) -> str:
    return base64.standard_b64encode(path.read_bytes()).decode("ascii")


def effective_mode(doc: Document, mode: str) -> str:
    """The mode the model really gets: scans and photos have no text layer, so text/hybrid become image."""
    if mode in ("text", "hybrid") and not doc.has_text_layer:
        return "image"
    return mode


def build_content(doc: Document, mode: str) -> list[dict]:
    """What the model sees, per input mode.

    text   - text layer only (cheapest; blind to layout and graphics such as rating bars)
    image  - page images only (what a phone photo gives us)
    hybrid - each page image followed by its text layer (image decides, text helps read digits)
    pdf    - the native PDF as a document block (the API renders pages + text itself)
    """
    mode = effective_mode(doc, mode)
    blocks: list[dict] = []
    if mode == "pdf":
        if doc.path.suffix.lower() != ".pdf":
            raise ExtractionError("mode 'pdf' needs a PDF input")
        blocks.append({"type": "document",
                       "source": {"type": "base64", "media_type": "application/pdf", "data": _b64(doc.path)}})
    else:
        for p in doc.pages:
            blocks.append({"type": "text", "text": f"=== Page {p.number} of {len(doc.pages)} ==="})
            if mode in ("image", "hybrid"):
                blocks.append({"type": "image",
                               "source": {"type": "base64", "media_type": p.media_type, "data": _b64(p.image_path)}})
            if mode in ("text", "hybrid") and p.text:
                label = "Text layer of this page (may be misaligned; the image decides)" if mode == "hybrid" \
                    else "Text of this page"
                blocks.append({"type": "text", "text": f"{label}:\n{p.text}"})
    blocks.append({"type": "text", "text": INSTRUCTION})
    return blocks


def _parse_json(text: str) -> dict:
    s = text.strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[1].rsplit("```", 1)[0]
    a, b = s.find("{"), s.rfind("}")
    if a < 0 or b < a:
        raise json.JSONDecodeError("no JSON object found", s, 0)
    return json.loads(s[a:b + 1])


def _schema_errors(data: dict) -> list[str]:
    v = jsonschema.Draft202012Validator(model_schema())
    return [f"{e.json_path}: {e.message[:160]}" for e in sorted(v.iter_errors(data), key=lambda e: e.json_path)]


def _call(client, params: dict, fallback: bool, model: str):
    if fallback and model in FALLBACK_MODELS:
        # On a safety-classifier decline the API re-runs the request on a fallback model
        # inside the same call, instead of returning nothing.
        with client.beta.messages.stream(**params, betas=[FALLBACK_BETA], fallbacks="default") as stream:
            return stream.get_final_message()
    with client.messages.stream(**params) as stream:
        return stream.get_final_message()


def _text(msg) -> str:
    if msg.stop_reason == "refusal":
        raise ExtractionError(f"model declined the request ({getattr(msg, 'stop_details', None)})")
    if msg.stop_reason == "max_tokens":
        raise ExtractionError(f"output hit max_tokens={MAX_TOKENS}; the JSON is incomplete")
    text = next((b.text for b in msg.content if b.type == "text"), None)
    if text is None:
        raise ExtractionError(f"no text block in response (stop_reason={msg.stop_reason})")
    return text


def extract(doc: Document, mode: str, model: str, effort: str | None, fallback: bool = True,
            client: anthropic.Anthropic | None = None) -> LLMResult:
    client = client or anthropic.Anthropic()
    messages = [{"role": "user", "content": build_content(doc, mode)}]
    base = dict(model=model, max_tokens=MAX_TOKENS,
                system=[{"type": "text", "text": system_prompt(), "cache_control": {"type": "ephemeral"}}],
                **({"output_config": {"effort": effort}} if effort else {}))
    t0 = time.monotonic()
    usage = []
    msg = _call(client, {**base, "messages": messages}, fallback, model)
    usage.append(msg.usage)
    text = _text(msg)
    repaired = False
    try:
        data = _parse_json(text)
        errors = _schema_errors(data)
    except json.JSONDecodeError as e:
        data, errors = None, [f"$: not valid JSON ({e})"]
    if errors:                                   # one repair round, append-only conversation
        repaired = True
        messages += [{"role": "assistant", "content": msg.content},
                     {"role": "user", "content": REPAIR.format(errors="\n".join(errors[:30]))}]
        msg = _call(client, {**base, "messages": messages}, fallback, model)
        usage.append(msg.usage)
        try:
            data = _parse_json(_text(msg))
        except json.JSONDecodeError as e:
            raise ExtractionError(f"response is not valid JSON after repair: {e}") from e
    latency_ms = int((time.monotonic() - t0) * 1000)

    in_tok = sum((u.input_tokens or 0) + (getattr(u, "cache_read_input_tokens", 0) or 0)
                 + (getattr(u, "cache_creation_input_tokens", 0) or 0) for u in usage)
    out_tok = sum(u.output_tokens or 0 for u in usage)
    return LLMResult(data=data, model=msg.model, latency_ms=latency_ms, input_tokens=in_tok,
                     output_tokens=out_tok, cost_usd=cost_usd(msg.model, in_tok, out_tok),
                     stop_reason=msg.stop_reason, repaired=repaired, input_mode=effective_mode(doc, mode))
