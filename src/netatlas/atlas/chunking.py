"""Structure-aware chunking of extracted pages and Markdown articles.

Chunks follow headings, paragraphs and sentences, never raw character counts.
Each chunk keeps the physical pages it came from, the printed pages only when
known, the chapter/section/subsection found in the text and flags for content
the extraction could not interpret (figures, tables, formulas, debris).
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from difflib import SequenceMatcher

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
# A trailing page number marks a TOC line; a year ("a década de 1990") does not.
_TOC_TAIL = re.compile(r"\s(?!(?:19|20)\d\d$)\d{1,4}$")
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
    toc_pages: set[int] = set()
    for p_index, (_, lines) in enumerate(page_lines):
        numbered = sum(1 for line in lines if _HEADING.match(line))
        if numbered >= TOC_HEADINGS:
            toc_pages.add(p_index)
        for l_index, line in enumerate(lines):
            toc = _CHAPTER_TOC.match(line)
            if toc:
                chapters.setdefault(int(toc.group(1)), toc.group(2).strip())
            heading = _heading_candidate(line)
            if heading and numbered < TOC_HEADINGS:
                candidates.append(heading)
                positions.append((p_index, l_index))
    accepted = {positions[i]: candidates[i] for i in _consistent_headings(candidates)}
    continued = _join_wrapped_titles(page_lines, accepted)
    # Chapter titles: the body's running headers first, the TOC fills gaps.
    casing = _casing(every_line)
    chapters = chapters | _running_titles(page_lines, accepted, casing)
    for heading in accepted.values():
        letters = [c for c in heading.title if c.isalpha()]
        if letters and sum(c.isupper() for c in letters) / len(letters) > 0.8:
            heading.title = _sentence_case(heading.title, casing)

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
    # Index, TOC and bibliography are kept but flagged: they list terms and
    # citations without explaining them, so retrieval leaves them out.
    region_flags: set[str] = set()
    for p_index, (page, lines) in enumerate(page_lines):
        ocr_flag = {"ocr"} if page.method == "ocr" else set()
        label = _back_matter(page.text)
        opening = _opening_chapter(lines, chapters, builder.context.get("chapter"))
        if label:
            emit()
            builder.flush(keep_overlap=False)
            builder.context = {"chapter_title": label}
            region_flags = {_REGION_FLAGS[label]} if label in _REGION_FLAGS else set()
        elif opening:
            emit()
            builder.flush(keep_overlap=False)
            builder.context = {"chapter": opening, "chapter_title": chapters[opening]}
            region_flags = set()
        page_flags = ocr_flag | region_flags
        if p_index in toc_pages:
            page_flags = page_flags | {"navigation"}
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
            closing = _CLOSING.get(_fold(line)) if line.isupper() else None
            if closing:
                emit()
                builder.flush(keep_overlap=False)
                kept = {k: builder.context.get(k) for k in ("chapter", "chapter_title")}
                builder.context = kept | {"section_title": closing[0]}
                region_flags = {closing[1]}
                page_flags = ocr_flag | region_flags
            if (p_index, l_index) in continued:
                continue  # already part of the heading above
            heading = accepted.get((p_index, l_index))
            if heading:
                emit()
                builder.flush(keep_overlap=False)
                _enter(builder, heading, chapters)
                region_flags = set()
                if (p_index, l_index + 1) in continued:
                    line = f"{line} {lines[l_index + 1]}"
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
            pending_flags |= page_flags
            if _CAPTION.match(line):
                pending_flags.add(
                    "table" if line.upper().startswith("TABELA") else "figure"
                )
            if _MATH.search(line) and len(line.split()) <= 10:
                pending_flags.add("formula")
    emit()
    builder.flush(keep_overlap=False)
    return builder.chunks


_UPPER_WORD = re.compile(r"^[A-ZÀ-Ý]+[:,]?$")


def _header_title(line: str) -> str | None:
    """Longest run of upper-case words in a running header ("A CAMADA DE REDE")."""
    runs, current = [], []
    for token in line.split():
        if _UPPER_WORD.match(token):
            current.append(token)
        else:
            runs.append(current)
            current = []
    runs.append(current)
    best = max(runs, key=lambda run: sum(len(t) for t in run))
    return " ".join(best) if len(best) >= 2 else None


def _running_titles(
    page_lines: list[tuple[Page, list[str]]],
    accepted: dict[tuple[int, int], _Heading],
    casing: dict[str, str],
) -> dict[int, str]:
    """Chapter titles read from running headers, corroborated by two pages.

    Runs seen in three or more chapters are the book title, never a chapter's.
    Case comes from how each word is usually written in the body text.
    """
    by_chapter: dict[int, Counter[str]] = {}
    chapters_of: dict[str, set[int]] = {}
    chapter = None
    for p_index, (page, _) in enumerate(page_lines):
        if _back_matter(page.text):
            chapter = None
        if chapter is None:
            first = [h for (pi, _), h in sorted(accepted.items()) if pi == p_index]
            chapter = first[0].key[0] if first else None
        if chapter is not None:
            seen = 0
            for raw in page.text.splitlines():
                line = _clean_line(raw)
                if not line:
                    continue
                seen += 1
                if seen > 3:
                    break
                title = _is_running_header(line) and _header_title(line)
                if title:
                    by_chapter.setdefault(chapter, Counter())[title] += 1
                    chapters_of.setdefault(title, set()).add(chapter)
        headings = [h for (pi, _), h in accepted.items() if pi == p_index]
        if headings:
            chapter = max(headings, key=lambda h: h.key).key[0]
    book = {t for t, chs in chapters_of.items() if len(chs) >= 3}
    book |= {t for t in chapters_of for b in book if b.startswith(t)}
    titles = {}
    for number, counts in by_chapter.items():
        ranked = [(n, t) for t, n in counts.most_common() if t not in book and n >= 2]
        if ranked:
            titles[number] = _sentence_case(ranked[0][1], casing)
    return titles


def _upper_share(text: str) -> float:
    letters = [c for c in text if c.isalpha()]
    return sum(c.isupper() for c in letters) / len(letters) if letters else 0.0


def _join_wrapped_titles(
    page_lines: list[tuple[Page, list[str]]],
    accepted: dict[tuple[int, int], _Heading],
) -> set[tuple[int, int]]:
    """Append the next line to capitalized headings that wrap onto it.

    Returns the positions of the lines consumed this way.
    """
    consumed = set()
    for (p_index, l_index), heading in accepted.items():
        lines = page_lines[p_index][1]
        if l_index + 1 >= len(lines) or _upper_share(heading.title) < 0.8:
            continue
        following = lines[l_index + 1]
        if (
            following
            and len(following) <= 70
            and sum(c.isalpha() for c in following) >= 3
            and _upper_share(following) >= 0.8
            and not re.search(r"\d", following)
            and not _CAPTION.match(following)
        ):
            heading.title = f"{heading.title} {following}"
            consumed.add((p_index, l_index + 1))
    return consumed


def _casing(lines: list[str]) -> dict[str, str]:
    """Most frequent written form of each word in running text.

    Lines mostly in capitals (headers, titles) and words that open a line or
    a sentence are skipped, so acronyms keep their capitals ("TCP") and
    ordinary words their lower case.
    """
    forms: Counter[str] = Counter()
    for line in lines:
        letters = [c for c in line if c.isalpha()]
        if not letters or sum(c.isupper() for c in letters) / len(letters) > 0.5:
            continue
        tokens = line.split()
        for previous, token in zip(["."] + tokens, tokens, strict=False):
            if previous[-1] in ".!?:":
                continue  # first word of a line or sentence: capitalized anyway
            word = token.strip(".,;:!?()[]\"'«»“”")
            for part in word.split("-"):  # "Voice-over-IP" teaches "IP" too
                if part.isalpha():
                    forms[part] += 1
    best: dict[str, str] = {}
    for word, _ in forms.most_common():
        best.setdefault(word.lower(), word)
    return best


def _sentence_case(title: str, casing: dict[str, str]) -> str:
    words = []
    for token in title.split():
        lead, core, trail = re.fullmatch(r"(\W*)(.*?)(\W*)", token).groups()
        if re.search(r"\d", core):
            words.append(token)  # "ASN.1", "802.11": kept as printed
            continue
        parts = [casing.get(part.lower(), part.lower()) for part in core.split("-")]
        words.append(lead + "-".join(parts) + trail)
    first = words[0]
    return " ".join([first[:1].upper() + first[1:], *words[1:]])


# End-of-chapter blocks (a line on its own): label shown, flag for ranking.
_CLOSING = {
    "exercicios": ("Exercícios", "exercise"),
    "exercicios de fixacao e perguntas": ("Exercícios", "exercise"),
    "problemas": ("Problemas", "exercise"),
    "tarefas de programacao": ("Tarefas de programação", "exercise"),
    "tarefas de programacao de sockets": ("Tarefas de programação", "exercise"),
    "wireshark lab": ("Wireshark Lab", "exercise"),
    "entrevista": ("Entrevista", "interview"),
}
_REGION_FLAGS = {
    "Sumário": "navigation",
    "Índice": "navigation",
    "Referências": "bibliography",
    "Bibliografia": "bibliography",
}


def _fold(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text)
    plain = "".join(c for c in plain if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", plain).split())


def _opening_chapter(
    lines: list[str], chapters: dict[int, str], current: int | None
) -> int | None:
    """Number of the chapter whose title (in capitals) opens this page.

    Only the chapter after the current one is considered, and the title must
    match ignoring case, accents and line breaks, with a small tolerance.
    """
    expected = (current or 0) + 1
    title = chapters.get(expected)
    if not title:
        return None
    words: list[str] = []
    for line in [line for line in lines if line][:6]:
        letters = [c for c in line if c.isalpha()]
        if len(letters) <= 2 and not words:
            continue  # chapter number or stray mark above the title
        if not letters or sum(c.isupper() for c in letters) / len(letters) < 0.7:
            break
        words.append(line)
    if not words:
        return None
    # Small OCR errors ("BEDES MULTIMÍDIA") are tolerated, nothing more.
    similarity = SequenceMatcher(None, _fold(" ".join(words)), _fold(title)).ratio()
    return expected if similarity >= 0.85 else None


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
