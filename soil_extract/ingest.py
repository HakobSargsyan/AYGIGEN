"""Input handling: work out what kind of file this is and prepare what the model sees.

- Digital PDF (has a text layer)  -> input_type "pdf_text": page text + page images
- Scanned PDF (no text layer)     -> input_type "pdf_scan": page images only
- Photo (jpg/png/webp)            -> input_type "photo": the image only

The text layer is also what the grounding check compares against. For scans and
photos there is no text layer, so grounding is reported as "not checked" (an OCR
step would close that gap; see DESIGN.md).
"""
from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from .config import CACHE_DIR, RENDER_DPI

IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
MIN_TEXT_CHARS = 40   # fewer characters than this on every page -> treat the PDF as a scan


@dataclass
class Page:
    number: int                 # 1-based
    image_path: Path
    media_type: str
    text: str | None            # text layer (layout-preserving), None for scans/photos


@dataclass
class Document:
    path: Path
    input_type: str             # pdf_text | pdf_scan | photo
    pages: list[Page] = field(default_factory=list)

    @property
    def has_text_layer(self) -> bool:
        return any(p.text for p in self.pages)


def _run(cmd: list[str]) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def _pdf_page_count(pdf: Path) -> int:
    return int(re.search(r"^Pages:\s+(\d+)", _run(["pdfinfo", str(pdf)]), re.M).group(1))


def _pdf_page_text(pdf: Path, page: int) -> str:
    return _run(["pdftotext", "-f", str(page), "-l", str(page), "-layout", str(pdf), "-"])


def _render_pages(pdf: Path) -> list[Path]:
    """Render every page to PNG once; cached by file content hash."""
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()[:16]
    out = CACHE_DIR / f"{digest}_{RENDER_DPI}dpi"
    pngs = sorted(out.glob("page-*.png"), key=lambda p: int(re.search(r"(\d+)", p.stem).group(1)))
    if pngs:
        return pngs
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run(["pdftoppm", "-r", str(RENDER_DPI), "-png", str(pdf), str(out / "page")], check=True)
    pngs = sorted(out.glob("page-*.png"), key=lambda p: int(re.search(r"(\d+)$", p.stem).group(1)))
    # pdftoppm pads numbers (page-01.png) depending on page count; normalise names
    for i, p in enumerate(pngs, 1):
        target = out / f"page-{i}.png"
        if p != target:
            shutil.move(p, target)
    return [out / f"page-{i}.png" for i in range(1, len(pngs) + 1)]


def load(path: str | Path) -> Document:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix in IMAGE_TYPES:
        return Document(path, "photo", [Page(1, path, IMAGE_TYPES[suffix], None)])
    if suffix != ".pdf":
        raise ValueError(f"unsupported file type: {path.name} (expected PDF or image)")

    n = _pdf_page_count(path)
    texts = [_pdf_page_text(path, i) for i in range(1, n + 1)]
    is_scan = all(len(t.strip()) < MIN_TEXT_CHARS for t in texts)
    images = _render_pages(path)
    pages = [Page(i, images[i - 1], "image/png", None if is_scan else texts[i - 1]) for i in range(1, n + 1)]
    return Document(path, "pdf_scan" if is_scan else "pdf_text", pages)


def norm(s: str) -> str:
    """Whitespace- and dash-insensitive form used by the grounding check."""
    s = s.replace(" ", " ").replace("–", "-").replace("−", "-")
    return re.sub(r"\s+", " ", s).strip()
