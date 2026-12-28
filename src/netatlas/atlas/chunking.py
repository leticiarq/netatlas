"""Structure-aware chunking of extracted pages and Markdown articles.

Chunks follow headings, paragraphs and sentences, never raw character counts.
Each chunk keeps the physical pages it came from, the printed pages only when
known, the chapter/section/subsection found in the text and flags for content
the extraction could not interpret (figures, tables, formulas, debris).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from netatlas.atlas.extract import is_debris_line

TARGET_TOKENS = 350
MAX_TOKENS = 600
OVERLAP_TOKENS = 60

_LIGATURES = str.maketrans(
    {"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl", "ﬅ": "st", "ﬆ": "st"}
)
_HEADER_MARK = re.compile(r"[•·∙*«»■+]")
_LONE_NUMBER = re.compile(r"^\W*\d{1,4}\W*$")
_CAPTION = re.compile(r"^(FIGURA|TABELA|QUADRO)\s?\d{1,2}\.\d{1,2}", re.I)
_HEADING = re.compile(r"^(\d{1,2})\.(\d{1,2})(?:\.(\d{1,2}))?\.?\s+([A-ZÀ-Ý].{2,118})$")
_TOC_TAIL = re.compile(r"\s\d{1,4}$")
_CHAPTER_TOC = re.compile(r"^Cap[ií]tulo\s+(\d{1,2})\s+(.+?)\s+\d{1,4}$")
_SENTENCE = re.compile(r"(?<=[.!?:;])\s+(?=[A-ZÀ-Ý0-9“\"(])")
_MATH = re.compile(r"[=≤≥≈×÷∑∏√∞±]")
_HYPHEN_END = re.compile(r"([A-Za-zÀ-ÿ]+)-$")
_FIRST_WORD = re.compile(r"^([a-zà-ÿ]+)")
# A page with this many numbered heading lines is a table of contents.
TOC_HEADINGS = 6
_BACK_MATTER = {
    "SUMÁRIO": "Sumário",
    "PREFÁCIO": "Prefácio",
    "ÍNDICE": "Índice",
    "REFERÊNCIAS": "Referências",
    "BIBLIOGRAFIA": "Bibliografia",
}


def estimate_tokens(text: str) -> int:
    """Conservative estimate: one token per three characters.

    Subword tokenizers usually produce fewer tokens than this for Portuguese,
    so budgets computed with it do not overflow the model context.
    """
    return -(-len(text) // 3)


@dataclass(frozen=True)
class Page:
    number: int
    text: str
    printed: int | None
    printed_source: str | None
    method: str


@dataclass
class Chunk:
    text: str
    tokens: int
    page_start: int | None = None
    page_end: int | None = None
    printed_start: int | None = None
    printed_end: int | None = None
    printed_source: str | None = None
    chapter: int | None = None
    chapter_title: str | None = None
    section: str | None = None
    section_title: str | None = None
    subsection: str | None = None
    subsection_title: str | None = None
    flags: set[str] = field(default_factory=set)
    unreadable_lines: int = 0

    @property
    def heading(self) -> str:
        parts = [
            self.chapter_title,
            self.section and f"{self.section} {self.section_title}",
            self.subsection and f"{self.subsection} {self.subsection_title}",
        ]
        return " · ".join(p for p in parts if p)


def _clean_line(line: str) -> str:
    line = unicodedata.normalize("NFC", line.translate(_LIGATURES))
    return re.sub(r"[ \t\u00a0]+", " ", line).strip()


def _is_running_header(line: str) -> bool:
    if _CAPTION.match(line) or _HEADING.match(line):
        return False
    letters = [c for c in line if c.isalpha()]
    upper = sum(1 for c in letters if c.isupper())
    return (
        len(letters) >= 8
        and upper / len(letters) >= 0.7
        and bool(_HEADER_MARK.search(line) or re.search(r"\d", line))
    )


def normalize_page(text: str) -> str:
    """Drop the running header and normalize spacing; keep every symbol."""
    lines = [_clean_line(line) for line in text.splitlines()]
    seen, after_header = 0, False
    for index, line in enumerate(lines):
        if not line:
            continue
        seen += 1
        if seen > 3:
            break
        if _is_running_header(line):
            lines[index], after_header = "", True
        elif after_header and _LONE_NUMBER.match(line):
            lines[index] = ""  # page number printed below the header text
        else:
            after_header = False
    return "\n".join(lines).strip("\n")


@dataclass
class _Sentence:
    text: str
    page: int
    paragraph: int
    flags: set[str]
    debris: int = 0
    last_page: int = 0


@dataclass
class _Heading:
    key: tuple[int, int, int]
    number: str
    title: str


def _heading_candidate(line: str) -> _Heading | None:
    match = _HEADING.match(line)
    if not match or _TOC_TAIL.search(line):
        return None
    chapter, section, sub, title = match.groups()
    number = ".".join(p for p in (chapter, section, sub) if p)
    return _Heading((int(chapter), int(section), int(sub or 0)), number, title)


def _consistent_headings(candidates: list[_Heading]) -> set[int]:
    """Longest increasing chain of heading numbers, one chapter step at a time.

    A global chain resists stray matches (cross-references, numbered lists)
    better than accepting headings greedily in reading order.
    """
    best = [1] * len(candidates)
    previous = [-1] * len(candidates)
    for i, current in enumerate(candidates):
        for j in range(i):
            earlier = candidates[j]
            if (
                earlier.key < current.key
                and current.key[0] - earlier.key[0] <= 1
                and best[j] + 1 > best[i]
            ):
                best[i], previous[i] = best[j] + 1, j
    if not candidates:
        return set()
    index = max(range(len(candidates)), key=lambda k: (best[k], -k))
    chain = set()
    while index != -1:
        chain.add(index)
        index = previous[index]
    return chain


def _join_lines(lines: list[str], hyphenated: set[str], words: set[str]) -> str:
    text = ""
    for line in lines:
        if not text:
            text = line
            continue
        end = _HYPHEN_END.search(text)
        start = _FIRST_WORD.match(line)
        if end and line[:1].isupper():
            text += line  # compound broken at its hyphen: Accept-Language
        elif end and start:
            left, right = end.group(1), start.group(1)
            joined = (left + right).lower()
            compound = f"{left}-{right}".lower()
            if compound in hyphenated and joined not in words:
                text += line  # legitimate hyphen at a line break
            else:
                text = text[:-1] + line
        else:
            text += " " + line
    return text


def _vocabulary(lines: list[str]) -> tuple[set[str], set[str]]:
    hyphenated, words = set(), set()
    for line in lines:
        tokens = line.split()
        for token in tokens[:-1] if line.endswith("-") else tokens:
            core = token.strip(".,;:!?()[]\"'«»“”").lower()
            if "-" in core.strip("-"):
                hyphenated.add(core)
            elif core.isalpha():
                words.add(core)
    return hyphenated, words


def _sentences(text: str) -> list[str]:
    return [s for s in _SENTENCE.split(text) if s.strip()]


class _Builder:
    def __init__(self, target: int, maximum: int, overlap: int) -> None:
        self.target, self.maximum, self.overlap = target, maximum, overlap
        self.chunks: list[Chunk] = []
        self.current: list[_Sentence] = []
        self.context: dict[str, object] = {}
        self.printed: dict[int, tuple[int | None, str | None]] = {}

    def tokens(self, items: list[_Sentence]) -> int:
        return estimate_tokens(self._text(items))

    @staticmethod
    def _text(items: list[_Sentence]) -> str:
        out = ""
        for index, item in enumerate(items):
            if index == 0:
                out = item.text
            elif item.paragraph != items[index - 1].paragraph:
                out += "\n\n" + item.text
            else:
                out += " " + item.text
        return out

    def add(self, sentence: _Sentence) -> None:
        candidate = self.current + [sentence]
        at_boundary = bool(self.current) and (
            sentence.paragraph != self.current[-1].paragraph
        )
        if self.current and (
            self.tokens(candidate) > self.maximum
            or (at_boundary and self.tokens(self.current) >= self.target)
        ):
            self.flush(keep_overlap=True)
            candidate = self.current + [sentence]
            if self.tokens(candidate) > self.maximum:
                self.current = []
        self.current.append(sentence)

    def flush(self, *, keep_overlap: bool) -> None:
        if not self.current:
            return
        items = self.current
        pages = [p for s in items for p in (s.page, s.last_page) if p]
        chunk = Chunk(
            text=self._text(items),
            tokens=self.tokens(items),
            flags=set().union(*(s.flags for s in items)),
            unreadable_lines=sum(s.debris for s in items),
            **self.context,  # type: ignore[arg-type]
        )
        if pages:
            chunk.page_start, chunk.page_end = min(pages), max(pages)
            start = self.printed.get(chunk.page_start, (None, None))
            end = self.printed.get(chunk.page_end, (None, None))
            if start[0] is not None and end[0] is not None:
                chunk.printed_start, chunk.printed_end = start[0], end[0]
                sources = {
                    self.printed.get(p, (None, None))[1]
                    for p in range(chunk.page_start, chunk.page_end + 1)
                }
                chunk.printed_source = (
                    "verified" if sources == {"verified"} else "inferred"
                )
                if None in sources:
                    chunk.printed_start = chunk.printed_end = None
                    chunk.printed_source = None
        if chunk.unreadable_lines:
            chunk.flags.add("unreadable")
        self.chunks.append(chunk)
        self.current = []
        if keep_overlap:
            tail: list[_Sentence] = []
            for item in reversed(items):
                if self.tokens([item, *tail]) > self.overlap:
                    break
                tail.insert(
                    0,
                    _Sentence(
                        item.text, item.page, item.paragraph, set(), 0, item.last_page
                    ),
                )
            if len(tail) < len(items):
                self.current = tail


def _page_lines(page: Page) -> list[str]:
    return normalize_page(page.text).split("\n")


def chunk_pages(
    pages: list[Page],
    *,
    target: int = TARGET_TOKENS,
    maximum: int = MAX_TOKENS,
    overlap: int = OVERLAP_TOKENS,
) -> list[Chunk]:
    """Split a document's pages (in physical order) into retrieval chunks."""
    page_lines = [(page, _page_lines(page)) for page in pages]
    every_line = [line for _, lines in page_lines for line in lines]
    hyphenated, words = _vocabulary(every_line)
    chapters: dict[int, str] = {}
    candidates: list[_Heading] = []
    positions: list[tuple[int, int]] = []
    for p_index, (_, lines) in enumerate(page_lines):
        numbered = sum(1 for line in lines if _HEADING.match(line))
        for l_index, line in enumerate(lines):
            toc = _CHAPTER_TOC.match(line)
            if toc:
                chapters.setdefault(int(toc.group(1)), toc.group(2).strip())
            heading = _heading_candidate(line)
            if heading and numbered < TOC_HEADINGS:
                candidates.append(heading)
                positions.append((p_index, l_index))
    accepted = {positions[i]: candidates[i] for i in _consistent_headings(candidates)}

    builder = _Builder(target, maximum, overlap)
    builder.printed = {p.number: (p.printed, p.printed_source) for p in pages}
    paragraph_id = 0
    pending: list[str] = []
    pending_page = 0
    last_page = 0
    pending_flags: set[str] = set()
    pending_debris = 0

    def emit() -> None:
        nonlocal pending, pending_flags, pending_debris, paragraph_id
        if pending:
            text = _join_lines(pending, hyphenated, words)
            for index, sentence in enumerate(_split_long(text, maximum)):
                builder.add(
                    _Sentence(
                        sentence,
                        pending_page,
                        paragraph_id,
                        set(pending_flags),
                        pending_debris if index == 0 else 0,
                        last_page,
                    )
                )
            paragraph_id += 1
            pending, pending_flags, pending_debris = [], set(), 0

    previous_number = None
    for p_index, (page, lines) in enumerate(page_lines):
        ocr_flag = {"ocr"} if page.method == "ocr" else set()
        label = _back_matter(page.text)
        if label:
            emit()
            builder.flush(keep_overlap=False)
            builder.context = {"chapter_title": label}
        continues = (
            previous_number == page.number - 1
            and pending
            and not re.search(r"[.!?:]$", pending[-1])
            and any(line for line in lines)
            and _FIRST_WORD.match(next(line for line in lines if line))
        )
        previous_number = page.number
        if not continues:
            emit()
        for l_index, line in enumerate(lines):
            if not line:
                emit()
                continue
            heading = accepted.get((p_index, l_index))
            if heading:
                emit()
                builder.flush(keep_overlap=False)
                _enter(builder, heading, chapters)
                builder.add(_Sentence(line, page.number, paragraph_id, set(ocr_flag)))
                paragraph_id += 1
                continue
            if is_debris_line(line):
                pending_debris += 1
                if not pending:
                    pending_page = page.number
                continue
            if not pending:
                pending_page = page.number
            last_page = page.number
            pending.append(line)
            pending_flags |= ocr_flag
            if _CAPTION.match(line):
                pending_flags.add(
                    "table" if line.upper().startswith("TABELA") else "figure"
                )
            if _MATH.search(line) and len(line.split()) <= 10:
                pending_flags.add("formula")
    emit()
    builder.flush(keep_overlap=False)
    return builder.chunks


def _back_matter(text: str) -> str | None:
    for line in text.splitlines():
        if line.strip():
            word = line.split()[0].strip(".:•*+")
            return _BACK_MATTER.get(word)
    return None


def _split_long(text: str, maximum: int) -> list[str]:
    sentences = _sentences(text)
    out = []
    for sentence in sentences:
        while estimate_tokens(sentence) > maximum:
            # A single "sentence" beyond the limit (lists, OCR without
            # punctuation) is cut at the last space before the limit.
            cut = sentence.rfind(" ", 0, maximum * 3)
            cut = cut if cut > 0 else maximum * 3
            out.append(sentence[:cut])
            sentence = sentence[cut:].lstrip()
        out.append(sentence)
    return out


def _enter(builder: _Builder, heading: _Heading, chapters: dict[int, str]) -> None:
    chapter = heading.key[0]
    context = builder.context
    if context.get("chapter") != chapter:
        context.clear()
        context["chapter"] = chapter
        context["chapter_title"] = chapters.get(chapter)
    if heading.key[2] == 0:
        context["section"], context["section_title"] = heading.number, heading.title
        context["subsection"] = context["subsection_title"] = None
    else:
        section = ".".join(heading.number.split(".")[:2])
        if context.get("section") != section:
            context["section"], context["section_title"] = section, None
        context["subsection"] = heading.number
        context["subsection_title"] = heading.title


_FRONT = re.compile(r"\A---\n(.*?)\n---\n", re.S)


def chunk_markdown(
    text: str,
    *,
    title: str | None = None,
    target: int = TARGET_TOKENS,
    maximum: int = MAX_TOKENS,
) -> list[Chunk]:
    """Chunk a NetAtlas Markdown article by `##`/`###` sections."""
    front = _FRONT.match(text)
    if front:
        for line in front.group(1).splitlines():
            if line.startswith("title:") and title is None:
                title = line.split(":", 1)[1].strip()
        text = text[front.end() :]
    sections: list[tuple[str | None, list[str]]] = [(None, [])]
    for line in text.splitlines():
        if line.startswith(":::"):
            continue  # rendering directives carry no prose
        heading = re.match(r"^#{2,4}\s+(.+)$", line)
        if heading:
            sections.append((heading.group(1).strip(), []))
        else:
            sections[-1][1].append(line)
    chunks = []
    for heading, lines in sections:
        body = "\n".join(lines).strip()
        if not body:
            continue
        builder = _Builder(target, maximum, OVERLAP_TOKENS)
        builder.context = {"chapter_title": title, "section_title": heading}
        prefix = [heading] if heading else []
        for index, paragraph in enumerate(prefix + re.split(r"\n\s*\n", body)):
            for sentence in _split_long(" ".join(paragraph.split()), maximum):
                builder.add(_Sentence(sentence, 0, index, set()))
        builder.flush(keep_overlap=False)
        chunks.extend(builder.chunks)
    return chunks
