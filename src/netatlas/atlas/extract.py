"""Page-oriented PDF text extraction with Poppler and optional local Tesseract OCR.

Documents are untrusted: external tools run with fixed argv, no shell, a minimal
environment, timeouts and one page at a time. Poppler does not execute embedded
JavaScript, attachments or links; nothing here asks it to.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

SAFE_PATH = "/usr/local/bin:/usr/bin:/bin"
MAX_PAGE_TEXT = 1_000_000
MIN_PAGE_CHARS = 100
# A page whose text layer has more unmapped glyphs than this is not trusted.
MAX_BAD_RATIO = 0.02


class ExtractionError(Exception):
    """A document or page could not be read; the message is safe to show."""


@dataclass(frozen=True)
class PdfInfo:
    pages: int
    encrypted: bool


@dataclass(frozen=True)
class PageQuality:
    characters: int
    private_ratio: float
    status: Literal["ok", "empty", "sparse", "garbled"]


def _tool(name: str) -> str:
    path = shutil.which(name, path=SAFE_PATH)
    if path is None:
        raise ExtractionError(f"ferramenta local ausente: {name}")
    return path


def _env() -> dict[str, str]:
    # No inherited secrets; OCR limited to one thread to protect small machines.
    return {"PATH": SAFE_PATH, "LC_ALL": "C.UTF-8", "OMP_THREAD_LIMIT": "1"}


def _run(argv: list[str], timeout: float) -> subprocess.CompletedProcess[bytes]:
    try:
        result = subprocess.run(
            argv,
            capture_output=True,
            timeout=timeout,
            env=_env(),
            stdin=subprocess.DEVNULL,
            check=False,
            # Own session: a terminal Ctrl-C pauses the import between pages
            # instead of killing the page being recognized.
            start_new_session=True,
        )
    except subprocess.TimeoutExpired:
        raise ExtractionError("tempo de extração esgotado") from None
    except OSError:
        raise ExtractionError("falha ao executar ferramenta de extração") from None
    return result


def check_pdf_header(path: Path) -> None:
    """Validate the real format: a PDF header within the first 1024 bytes."""
    with path.open("rb") as handle:
        head = handle.read(1024)
    if b"%PDF-" not in head:
        raise ExtractionError("o arquivo não é um PDF")


def pdf_info(path: Path, *, timeout: float = 30) -> PdfInfo:
    """Read page count and encryption state without loading the document."""
    check_pdf_header(path)
    result = _run([_tool("pdfinfo"), str(path)], timeout)
    text = result.stdout.decode("utf-8", "replace")
    if result.returncode != 0:
        if b"ncrypt" in result.stderr or b"assword" in result.stderr:
            raise ExtractionError("PDF criptografado ou protegido por senha")
        raise ExtractionError("PDF corrompido ou ilegível")
    pages = re.search(r"^Pages:\s+(\d+)\s*$", text, re.M)
    encrypted = re.search(r"^Encrypted:\s+(\w+)", text, re.M)
    if pages is None or int(pages.group(1)) < 1:
        raise ExtractionError("PDF sem páginas legíveis")
    return PdfInfo(
        pages=int(pages.group(1)),
        encrypted=bool(encrypted and encrypted.group(1) == "yes"),
    )


def page_text(path: Path, page: int, *, timeout: float = 60) -> str:
    """Extract one physical page (1-based) from the text layer."""
    tool = _tool("pdftotext")
    result = _run(
        [tool, "-f", str(page), "-l", str(page), "-layout", "-enc", "UTF-8"]
        + [str(path), "-"],
        timeout,
    )
    if result.returncode != 0:
        stderr = result.stderr.decode("utf-8", "replace")
        if "first page" in stderr.lower() or "wrong page range" in stderr.lower():
            raise ExtractionError("página fora do documento")
        raise ExtractionError("falha ao extrair texto da página")
    if len(result.stdout) > MAX_PAGE_TEXT:
        raise ExtractionError("texto da página excede o limite")
    return result.stdout.decode("utf-8", "replace").replace("\f", "")


def assess(text: str) -> PageQuality:
    """Classify a page's text layer; math symbols are valid, unmapped glyphs not."""
    visible = [c for c in text if not c.isspace()]
    if not visible:
        return PageQuality(0, 0.0, "empty")
    bad = sum(
        1 for c in visible if c == "\ufffd" or unicodedata.category(c) in {"Co", "Cn"}
    )
    ratio = bad / len(visible)
    if ratio > MAX_BAD_RATIO:
        return PageQuality(len(visible), ratio, "garbled")
    if len(visible) < MIN_PAGE_CHARS:
        return PageQuality(len(visible), ratio, "sparse")
    return PageQuality(len(visible), ratio, "ok")


def ocr_available(lang: str = "por") -> bool:
    """True when the local Tesseract binary and the language data exist."""
    try:
        result = _run([_tool("tesseract"), "--list-langs"], 15)
    except ExtractionError:
        return False
    langs = (result.stdout + result.stderr).decode("utf-8", "replace").split()
    return result.returncode == 0 and lang in langs


def ocr_page(
    path: Path,
    page: int,
    *,
    workdir: Path,
    lang: str = "por",
    max_pixels: int = 2800,
    timeout: float = 180,
) -> str:
    """Render one page to a bounded grayscale image and OCR it locally.

    `max_pixels` caps the longest side, so a hostile page size cannot force
    a huge bitmap. Temporaries live in a private directory removed afterwards.
    """
    renderer, recognizer = _tool("pdftoppm"), _tool("tesseract")
    with tempfile.TemporaryDirectory(dir=workdir, prefix="ocr-") as directory:
        image = str(Path(directory) / "page")
        render = _run(
            [renderer, "-f", str(page), "-l", str(page), "-gray", "-png"]
            + ["-scale-to", str(max_pixels), "-singlefile", str(path), image],
            timeout,
        )
        if render.returncode != 0 or not Path(image + ".png").is_file():
            raise ExtractionError("falha ao renderizar a página para OCR")
        out = str(Path(directory) / "text")
        result = _run([recognizer, image + ".png", out, "-l", lang], timeout)
        text_file = Path(out + ".txt")
        if result.returncode != 0 or not text_file.is_file():
            raise ExtractionError("falha no OCR local")
        if text_file.stat().st_size > MAX_PAGE_TEXT:
            raise ExtractionError("texto do OCR excede o limite")
        return text_file.read_text(encoding="utf-8", errors="replace")


# Header separators as printed ("•") and as OCR tends to read them.
_BULLET = r"[•·∙*«»■+]"
# Large header digits are sometimes split by a space ("22 6", "1 59").
_DIGITS = r"(\d(?: ?\d){0,3})"
_HEAD_LEFT = re.compile(rf"^\s*{_DIGITS}\s*{_BULLET}")
_HEAD_RIGHT = re.compile(rf"{_BULLET}\s*{_DIGITS}\s*$")
_ONLY_NUMBER = re.compile(r"^\s*(\d{1,4})\s*$")


def printed_page_candidate(text: str) -> int | None:
    """Read a printed page number from the running header, when present.

    This is a candidate only: callers must confirm it against neighbouring
    pages before treating it as a verified printed page.
    """
    lines = [line for line in text.splitlines() if line.strip()][:3]
    for index, line in enumerate(lines):
        for pattern in (_HEAD_LEFT, _HEAD_RIGHT):
            match = pattern.search(line)
            if match:
                return int(match.group(1).replace(" ", ""))
        if (
            index
            and _ONLY_NUMBER.match(line)
            and re.search(rf"{_BULLET}\s*$", lines[index - 1])
        ):
            return int(line.strip())
    return None


_VOWEL = re.compile(r"[aeiouyáéíóúâêôãõàAEIOUYÁÉÍÓÚÂÊÔÃÕÀ]")
_ACRONYM = re.compile(r"^[A-Z]{2,8}\d*[a-z]?$")
_STRIP = ".,;:!?()[]\"'«»“”"
_DEBRIS_MARK = re.compile(r"[\[\]{}|\\~^]")


def _wordlike(token: str) -> bool:
    core = token.strip(_STRIP)
    if not core:
        return False
    if core[0].isdigit() or _ACRONYM.match(core):
        return True
    return (
        len(core) >= 2 and bool(_VOWEL.search(core)) and any(c.isalpha() for c in core)
    )


def is_debris_line(line: str) -> bool:
    """Recognize OCR debris from figures and equations with high confidence.

    Only lines that are mostly non-words, or that carry bracket/pipe marks and
    no real word, qualify. Garbled lines that still look like words (common
    in equations) are not debris: callers keep them and flag the content.
    """
    tokens = line.split()
    if not tokens:
        return False
    words = [t for t in tokens if _wordlike(t)]
    if len(words) / len(tokens) < 0.5:
        return True
    long_word = any(len(t.strip(_STRIP)) >= 3 and _VOWEL.search(t) for t in tokens)
    return bool(_DEBRIS_MARK.search(line)) and not long_word
