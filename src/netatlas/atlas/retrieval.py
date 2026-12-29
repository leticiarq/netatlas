"""Lexical retrieval over the private FTS5 index.

Pipeline: validate → normalize → group terms into concepts (with synonyms and
acronyms) → FTS5 MATCH with bound parameters → rank (BM25, heading weight,
source priority, concept coverage) → deduplicate → respect a token budget.
This module never calls a model; the optional rewrite lives in atlas/rag.py.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

from netatlas.atlas.synonyms import GROUPS, STOPWORDS

MAX_QUESTION = 500
MAX_EXCERPT = 300
_TOKEN = re.compile(r"[a-z0-9]+(?:[-./][a-z0-9]+)*")
_MARK_OPEN, _MARK_CLOSE = "\x02", "\x03"


class QueryError(ValueError):
    """The question cannot be searched; the message is safe to show."""


class NoTerms(QueryError):
    """Only common words: nothing to match literally."""


def normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def _tokens(text: str) -> list[str]:
    return _TOKEN.findall(normalize(text))


_PHRASES: dict[tuple[str, ...], int] = {}
for _index, _group in enumerate(GROUPS):
    for _variant in _group:
        _PHRASES[tuple(_tokens(_variant))] = _index
_LONGEST = max(len(key) for key in _PHRASES)


def analyze_question(question: str) -> list[list[str]]:
    """Return concepts: each a list of normalized variants (first = as asked)."""
    if not isinstance(question, str):
        raise QueryError("pergunta inválida")
    if any(unicodedata.category(c) == "Cc" and c not in "\n\t" for c in question):
        raise QueryError("a pergunta contém caracteres de controle")
    if not question.strip() or len(question) > MAX_QUESTION:
        raise QueryError(f"a pergunta deve ter entre 1 e {MAX_QUESTION} caracteres")
    tokens = _tokens(question)
    concepts: list[list[str]] = []
    groups_seen: set[int] = set()
    index = 0
    while index < len(tokens):
        for size in range(min(_LONGEST, len(tokens) - index), 0, -1):
            key = tuple(tokens[index : index + size])
            group = _PHRASES.get(key)
            if group is not None and (size > 1 or key[0] not in STOPWORDS):
                if group not in groups_seen:
                    groups_seen.add(group)
                    asked = " ".join(key)
                    variants = [asked] + [
                        " ".join(_tokens(v))
                        for v in GROUPS[group]
                        if " ".join(_tokens(v)) != asked
                    ]
                    concepts.append(variants)
                index += size
                break
        else:
            token = tokens[index]
            if token not in STOPWORDS and (len(token) > 1 or token.isdigit()):
                if [token] not in concepts:
                    concepts.append([token])
            index += 1
    if not concepts:
        raise NoTerms("a pergunta não contém termos pesquisáveis")
    return concepts[:12]


def _quote(term: str) -> str:
    return '"' + term.replace('"', '""') + '"'


def _variant_expression(variant: str) -> str:
    words = _tokens(variant)
    if len(words) == 1 and words[0].isalpha() and len(words[0]) >= 6:
        stem = words[0][: max(5, len(words[0]) - 2)]
        return _quote(stem) + "*"  # light stemming: plurals and gender
    # Multi-word variants (and tokens with -./) become phrases.
    return _quote(" ".join(re.split(r"[-./]", " ".join(words))))


def fts_query(concepts: list[list[str]], *, require_all: bool = False) -> str:
    """Build a MATCH expression in which every user term is a quoted string."""
    parts = []
    for variants in concepts:
        options = " OR ".join(_variant_expression(v) for v in variants if v.strip())
        if options:
            parts.append(f"({options})")
    return (" AND " if require_all else " OR ").join(parts)


@dataclass
class SearchFilters:
    document_ids: list[str] | None = None
    chapter: int | None = None
    category: str | None = None


@dataclass
class Hit:
    chunk_id: int
    document_id: str
    document_title: str
    authors: list[str]
    edition: str | None
    category: str
    kind: str
    origin: str  # "import" (books, primary) or "netatlas" (complementary)
    priority: int
    score: float
    text: str
    tokens: int
    heading: str
    page_start: int | None
    page_end: int | None
    printed_start: int | None
    printed_end: int | None
    printed_source: str | None
    chapter: int | None
    chapter_title: str | None
    section: str | None
    section_title: str | None
    subsection: str | None
    subsection_title: str | None
    flags: list[str]
    route: str | None = None
    excerpt: list[dict[str, Any]] = field(default_factory=list)
    coverage: float = 0.0  # share of the question's concepts found in the chunk
    similarity: float | None = None  # cosine, when the semantic search found it


def plain_excerpt(snippet: str) -> str:
    """Drop Markdown marks from a NetAtlas snippet, keeping the match markers.

    A snippet may start or end inside a mark, so leftovers are removed too.
    """
    text = re.sub(r"\[([^\[\]]+)\]\([^()\s]*\)?", r"\1", snippet)
    text = re.sub(r"(?m)^[ \t]*\|?[ \t:|-]*-{3,}[ \t:|-]*$", "", text)
    text = re.sub(r"(?m)^[ \t]*(?:#{1,6}|>)[ \t]+", "", text)
    text = re.sub(r"(?m)^[ \t]*\|[ \t]*|[ \t]*\|[ \t]*$", "", text)
    text = re.sub(r"[ \t]+\|[ \t]+", " · ", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"(?<!\w)([*_])(?=\S)([^*_\n]+)(?<=\S)\1(?!\w)", r"\2", text)
    text = re.sub(r"(?<!\w)\*\*(?=\S)|(?<=\S)\*\*(?!\w)", "", text)
    return re.sub(r"\s+", " ", text.replace("`", "")).strip()


def _segments(snippet: str) -> list[dict[str, Any]]:
    """Turn FTS5 highlight markers into plain {text, match} segments."""
    out, budget = [], MAX_EXCERPT
    for part in re.split(f"({_MARK_OPEN}.*?{_MARK_CLOSE})", snippet):
        if not part or budget <= 0:
            continue
        match = part.startswith(_MARK_OPEN)
        text = part.strip(_MARK_OPEN + _MARK_CLOSE)[:budget]
        budget -= len(text)
        out.append({"text": text, "match": match})
    return out


# Exercises and interviews mention topics without explaining them: they stay
# searchable but rank below explanatory text.
EXERCISE_WEIGHT = 0.4

_SQL = """
SELECT c.*, d.title AS document_title, d.authors, d.edition, d.category, d.kind,
       d.route AS document_route, d.origin,
       d.priority, bm25(chunks_fts, 3.0, 1.0) AS rank,
       snippet(chunks_fts, 1, char(2), char(3), '…', 28) AS snippet
FROM chunks_fts
JOIN chunks c ON c.id = chunks_fts.rowid
JOIN documents d ON d.id = c.document_id
WHERE chunks_fts MATCH ?
  AND d.enabled = 1 AND d.status IN ('indexed', 'partial')
  AND NOT EXISTS (
    SELECT 1 FROM json_each(c.flags) WHERE value IN ('navigation', 'bibliography')
  )
"""


def filter_clause(filters: SearchFilters) -> tuple[str, list[Any]]:
    """The user's filters as SQL conditions with bound parameters."""
    sql, params = "", []
    if filters.document_ids is not None:
        ids = [i for i in filters.document_ids if re.fullmatch(r"[0-9a-f]{32}", i)]
        sql += f" AND d.id IN ({','.join('?' * len(ids)) or 'NULL'})"
        params += ids
    if filters.chapter is not None:
        sql += " AND c.chapter = ?"
        params.append(filters.chapter)
    if filters.category is not None:
        sql += " AND d.category = ?"
        params.append(filters.category)
    return sql, params


def _run(db: Any, query: str, filters: SearchFilters, origin: str) -> list[Any]:
    """Candidates from one origin, so neither can crowd the other out."""
    clause, extra = filter_clause(filters)
    sql, params = _SQL + " AND d.origin = ?" + clause, [query, origin, *extra]
    # Priority weighs before the cut (rank < 0: more negative is better).
    sql += " ORDER BY rank * (1 + d.priority / 100.0) LIMIT 60"
    return db.execute(sql, params).fetchall()


def _coverage(row: Any, concepts: list[list[str]]) -> float:
    haystack = " " + " ".join(_tokens(row["heading"] + " " + row["text"])) + " "
    found = 0
    for variants in concepts:
        for variant in variants:
            words = _tokens(variant)
            needle = " ".join(words)
            if len(words) == 1 and len(needle) >= 6:
                needle = needle[: max(5, len(needle) - 2)]
                if f" {needle}" in haystack:
                    found += 1
                    break
            elif f" {needle} " in haystack:
                found += 1
                break
    return found / len(concepts)


def _similar(a: str, b: str) -> bool:
    left, right = set(_tokens(a)), set(_tokens(b))
    if not left or not right:
        return False
    return len(left & right) / len(left | right) > 0.8


def search(
    kb: Any,
    question: str,
    *,
    limit: int = 6,
    token_budget: int | None = None,
    filters: SearchFilters | None = None,
) -> list[Hit]:
    """Search enabled, indexed documents; return at most `limit` ranked hits."""
    if not 1 <= limit <= 20:
        raise QueryError("limite de resultados entre 1 e 20")
    concepts = analyze_question(question)
    filters = filters or SearchFilters()
    rows: dict[int, tuple[Any, float]] = {}
    with kb._connect() as db:
        for strict in (True, False):
            if strict and len(concepts) == 1:
                continue
            query = fts_query(concepts, require_all=strict)
            candidates = [
                row
                for origin in ("import", "netatlas")
                for row in _run(db, query, filters, origin)
            ]
            for row in candidates:
                if row["id"] in rows:
                    continue
                coverage = _coverage(row, concepts)
                score = -row["rank"] * (1 + row["priority"] / 100) * (1 + coverage)
                if strict:
                    score *= 1.5
                if {"exercise", "interview"} & set(json.loads(row["flags"])):
                    score *= EXERCISE_WEIGHT
                rows[row["id"]] = (row, score)
    return select(list(rows.values()), concepts, limit, token_budget)


# Selection rule (documented in docs/assistant/knowledge-base.md).
# BM25 scores are not comparable between sources: NetAtlas texts are short and
# their titles repeat the topic, so they always score higher than a book page.
# Relevance is therefore normalized within each origin (score / best score of
# that origin), and the origin weight is a mild preference, not a quota.
ORIGIN_WEIGHT = {"import": 1.0, "netatlas": 0.9}
RELATIVE_FLOOR = 0.25  # drop candidates below this fraction of their origin's best
MIN_COVERAGE = 0.5  # with 2+ concepts, a chunk must cover half of them
PER_NETATLAS_DOCUMENT = 2  # diversity: short articles and the glossary


def select(
    scored: list[tuple[Any, float]],
    concepts: list[list[str]],
    limit: int,
    token_budget: int | None,
) -> list[Hit]:
    """Order scored candidates and keep the relevant, diverse, non-duplicate ones."""
    coverage = {row["id"]: _coverage(row, concepts) for row, _ in scored}
    if len(concepts) > 1:
        scored = [
            (row, score) for row, score in scored if coverage[row["id"]] >= MIN_COVERAGE
        ]
    best: dict[str, float] = {}
    for row, score in scored:
        best[row["origin"]] = max(best.get(row["origin"], 0.0), score)
    relevance = []
    for row, score in scored:
        share = score / best[row["origin"]] if best[row["origin"]] > 0 else 0.0
        if share >= RELATIVE_FLOOR:
            weight = ORIGIN_WEIGHT.get(row["origin"], 0.9)
            relevance.append((row, round(share * weight, 4)))
    hits: list[Hit] = []
    used = 0
    per_document: dict[str, int] = {}
    for row, value in sorted(relevance, key=lambda item: -item[1]):
        document = row["document_id"]
        if (
            row["origin"] != "import"
            and per_document.get(document, 0) >= PER_NETATLAS_DOCUMENT
        ):
            continue
        if admit(hits, row["text"], row["tokens"], used, token_budget):
            hits.append(hit_from_row(row, value, coverage[row["id"]]))
            used += row["tokens"]
            per_document[document] = per_document.get(document, 0) + 1
            if len(hits) >= limit:
                break
    return hits


def admit(
    hits: list[Hit], text: str, tokens: int, used: int, budget: int | None
) -> bool:
    """Skip near-duplicates and chunks that would exceed the token budget.

    Distinct chunks of one page are kept: a page holds about three of them.
    """
    duplicate = any(_similar(h.text, text) for h in hits)
    over = budget is not None and hits and used + tokens > budget
    return not duplicate and not over


def hit_from_row(row: Any, score: float, coverage: float = 0.0) -> Hit:
    return Hit(
        chunk_id=row["id"],
        document_id=row["document_id"],
        document_title=row["document_title"],
        authors=json.loads(row["authors"]),
        edition=row["edition"],
        category=row["category"],
        origin=row["origin"],
        kind=row["kind"],
        priority=row["priority"],
        score=round(score, 4),
        text=row["text"],
        tokens=row["tokens"],
        heading=row["heading"],
        page_start=row["page_start"],
        page_end=row["page_end"],
        printed_start=row["printed_start"],
        printed_end=row["printed_end"],
        printed_source=row["printed_source"],
        chapter=row["chapter"],
        chapter_title=row["chapter_title"],
        section=row["section"],
        section_title=row["section_title"],
        subsection=row["subsection"],
        subsection_title=row["subsection_title"],
        flags=json.loads(row["flags"]),
        route=row["route"] or row["document_route"],
        excerpt=_segments(
            plain_excerpt(row["snippet"] or "")
            if row["origin"] == "netatlas"
            else row["snippet"] or ""
        ),
        coverage=round(coverage, 3),
    )


RRF_K = 10


def fuse(*ranked: list[Hit], limit: int) -> list[Hit]:
    """Reciprocal rank fusion: chunks found by both searches rise to the top."""
    scores: dict[int, float] = {}
    first: dict[int, Hit] = {}
    for hits in ranked:
        for rank, hit in enumerate(hits):
            scores[hit.chunk_id] = scores.get(hit.chunk_id, 0.0) + 1 / (
                RRF_K + rank + 1
            )
            first.setdefault(hit.chunk_id, hit)
    order = sorted(scores, key=lambda chunk: -scores[chunk])
    return [first[chunk] for chunk in order[:limit]]
