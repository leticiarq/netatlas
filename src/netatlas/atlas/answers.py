"""Structured answers without any model: rules over content that already exists.

The question is classified by keywords, the best NetAtlas page is chosen from
the retrieval results and the catalog, and whole sections of that single page
are shown in their original order. Nothing is written, summarized or stitched
together here: every text comes from the glossary, a protocol's metadata or an
article, and the book only contributes locations and short excerpts.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

from netatlas.atlas import catalog
from netatlas.atlas.documents import text_source_id
from netatlas.atlas.retrieval import Hit, QueryError, analyze_question, normalize
from netatlas.atlas.tools import recommend

MAX_SECTIONS = 3
MAX_REFERENCES = 4

# -- 1. What kind of question is it? -------------------------------------------
LABELS = {
    "definicao": "Definição",
    "funcionamento": "Funcionamento",
    "comparacao": "Comparação",
    "pratica": "Aplicação prática",
    "bibliografia": "Consulta bibliográfica",
    "estudo": "Orientação de estudos",
    "plataforma": "Uso da plataforma",
    "interpretacao": "Interpretação de resultados",
}
# First match wins; patterns run on accent-free lower-case text.
_RULES: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (name, re.compile(pattern))
    for name, pattern in (
        (
            "bibliografia",
            r"\bkurose\b|\bbibliogra|\breferencias?\b|\b(qual|que|em que) "
            r"(capitulo|secao|pagina)|\bno livro\b|\bpaginas? do livro\b",
        ),
        (
            "estudo",
            r"\b(estudar|estudo|aprender|por onde comec\w+|roteiro de estud\w+)\b",
        ),
        (
            "comparacao",
            r"\bdiferencas?\b|\bversus\b|\bvs\b|\bem vez de\b|"
            r"\bcompar(?:e|ar|acao|ando|ativo)\b|"
            r"\bou\b.*\bqual\b|\bqual\b.*\bou\b|\b\w+ x \w+",
        ),
        ("interpretacao", r"\binterpret\w+"),
        (
            "plataforma",
            r"\bnetatlas\b|\bplataforma\b|\bna (tela|pagina|ferramenta)\b",
        ),
        (
            "pratica",
            r"\b(como|onde) (eu )?(posso )?(test|verific|medi|med|calcul|analis|"
            r"captur|monitor|configur|diagnostic|identific|descobr|encontr|ver\b)|"
            r"\bcomo saber (se|qual)\b|\bna pratica\b",
        ),
        (
            "funcionamento",
            r"\bcomo\b|\bpor ?que\b|\bfunciona\w*|\betapas\b|\bo que acontece\b",
        ),
    )
)


def classify(question: str) -> str:
    text = normalize(question)
    if measure(question):
        return "interpretacao"
    for name, pattern in _RULES:
        if pattern.search(text):
            return name
    return "definicao"


# -- 2. A value the existing deterministic rules can interpret ------------------
_NUMBER = r"(\d{1,6}(?:[.,]\d{1,3})?)"
_MS = rf"{_NUMBER}\s*(?:ms|milissegundos?)\b"


def _value(text: str) -> float | int:
    number = float(text.replace(",", "."))
    return int(number) if number.is_integer() else number


def measure(question: str) -> dict[str, Any] | None:
    """Metric and value named in the question, for `interpret.js` in the UI."""
    text = normalize(question)
    percent = re.search(rf"{_NUMBER}\s*(?:%|por cento)", text)
    if percent and re.search(r"\bperd(a|e|as|eu|endo|idos)\b", text):
        value = _value(percent.group(1))
        return {"metric": "loss", "value": value} if 0 < value <= 100 else None
    delay = re.search(_MS, text)
    if delay:
        metric = "jitter" if re.search(r"\bjitter|variacao\b", text) else "latency"
        return {"metric": metric, "value": _value(delay.group(1))}
    code = re.search(r"\b(?:http|erro|codigo|status)\s+(?:http\s+)?([1-5]\d\d)\b", text)
    if code:
        return {"metric": "http", "value": int(code.group(1))}
    if "nxdomain" in text:
        return {"metric": "dns", "value": "nxdomain"}
    if re.search(r"\bconexao recusada\b|\bconnection refused\b", text):
        return {"metric": "tcp", "value": "refused"}
    if re.search(r"\b(conexao|porta|tcp)\b.*\b(timeout|tempo esgotado)\b", text):
        return {"metric": "tcp", "value": "timeout"}
    return None


# -- 3. Pages of the educational area, split in sections --------------------------
@dataclass(frozen=True)
class Section:
    title: str
    markdown: str


@dataclass(frozen=True)
class Page:
    kind: str  # "articles", "protocols" or "help"
    title: str
    route: str
    document_id: str
    meta: dict[str, str]
    sections: tuple[Section, ...]
    item: dict[str, Any] = field(hash=False, default_factory=dict)


_FACTS = (
    ("purpose", "Finalidade"),
    ("layer", "Camada"),
    ("transport", "Transporte"),
    ("ports", "Portas"),
)
# Closing sections of every article: exercises and cross-cutting remarks.
_CLOSING = ("perguntas de revisao", "aplicacao no netatlas", "relacao com ciber")


def _split(source: str) -> tuple[dict[str, str], tuple[Section, ...]]:
    meta: dict[str, str] = {}
    body = source.replace("\r\n", "\n")
    if body.startswith("---\n"):
        head, _, body = body[4:].partition("\n---\n")
        for match in re.finditer(r"(?m)^([a-z_]+):[ \t]+(\S.*)$", head):
            meta[match.group(1)] = match.group(2).strip()
    sections: list[tuple[str, list[str]]] = []
    fenced = False
    for line in body.split("\n"):
        if line.startswith("```"):
            fenced = not fenced
        if line.startswith("## ") and not fenced:
            sections.append((line[3:].strip(), []))
        elif sections:
            sections[-1][1].append(line)
    return meta, tuple(Section(t, "\n".join(b).strip()) for t, b in sections)


@lru_cache(maxsize=1)
def pages() -> dict[str, Page]:
    """Route → page, for the articles, protocols and help shipped with NetAtlas."""
    data = catalog.load_catalog()
    found: dict[str, Page] = {}
    for kind in ("articles", "protocols", "help"):
        for item in data[kind]:
            text = catalog.read_content(item["file"])
            if text is None:
                continue
            meta, sections = _split(text)
            found[item["route"]] = Page(
                kind=kind,
                title=item.get("title") or f"{item['acronym']} — {item['name']}",
                route=item["route"],
                document_id=text_source_id(f"netatlas:{kind}/{item['id']}"),
                meta=meta,
                sections=sections,
                item=item,
            )
    return found


def without_labs(markdown: str) -> str:
    """Labs become buttons of the answer, so their inline cards are dropped."""
    kept = re.sub(r"(?m)^::: (?:lab|experiment) .*$", "", markdown)
    return re.sub(r"\n{3,}", "\n\n", kept).strip()


# -- 4. Which page answers? -----------------------------------------------------
# Words that say what the person wants, not the subject of the question.
_INTENT = frozenset(
    """
    aprender capitulo comeco comecar conteudo dever devo entender estudar estudo
    interpretar interpreto kurose livro netatlas pagina plataforma preciso quero
    roteiro saber secao tela usar uso usando
    """.split()
)


def _padded(text: str) -> str:
    """Accent-free words without plural "s", padded for whole-word lookups."""
    words = re.findall(r"[a-z0-9]+", normalize(text))
    return " " + " ".join(w.removesuffix("s") if len(w) > 3 else w for w in words) + " "


def _named(concept: list[str], text: str) -> bool:
    """Whether any variant of the concept appears as whole words in `text`."""
    return any(_padded(variant) in text for variant in concept)


def _concepts(question: str) -> list[list[str]]:
    try:
        found = analyze_question(question)
    except QueryError:
        return []
    return [concept for concept in found if concept[0] not in _INTENT]


def rank_pages(
    question: str, concepts: list[list[str]], hits: list[Hit], category: str
) -> list[tuple[float, bool, Page]]:
    """(score, named in the question, page), best first.

    A page scores for the question's concepts in its title and keywords and
    for the position of its chunks (or of a glossary entry that links to it)
    in the retrieval results.
    """
    by_document = {page.document_id: page for page in pages().values()}
    links = {g["route"]: g["link"] for g in catalog.load_catalog()["glossary"]}
    found: dict[str, float] = {}
    rank = 0
    for hit in hits:
        if hit.origin == "import":
            continue
        rank += 1
        page = by_document.get(hit.document_id)
        route = page.route if page else links.get(hit.route or "")
        if route:
            found[route] = found.get(route, 0.0) + 1 / rank
    asked = _padded(question)
    entry = _definition_entry(question, concepts)
    if entry and entry["link"]:
        found[entry["link"]] = found.get(entry["link"], 0.0) + 0.7
    wants_help = category in {"plataforma", "pratica", "interpretacao"}
    if category in {"plataforma", "pratica"}:
        for tool in recommend(question)["tools"][:1]:
            if tool["guide"]:
                found[tool["guide"]] = found.get(tool["guide"], 0.0) + 1
    ranked = []
    for page in pages().values():
        title = _padded(page.title)
        keywords = _padded(" | ".join(page.item.get("keywords") or []))
        total = max(1, len(concepts))
        in_title = sum(_named(c, title) for c in concepts) / total
        in_keywords = sum(_named(c, keywords) for c in concepts) / total
        score = 2 * in_title + in_keywords + found.get(page.route, 0.0)
        if _padded(re.split(r" [—–-] ", page.title)[0]) in asked:
            score += 1  # the whole name of the page is in the question
        if not score:
            continue
        if category == "estudo":  # studies start at the introductory pages
            score += 0.5 * (page.item.get("level") == "Iniciante")
            score += 0.5 * page.route.startswith("#learning/fundamentals/")
        if page.kind == "help":
            score *= 1.6 if wants_help else 0.4
        elif page.kind == "protocols":
            score *= 0.5  # shorter reference card: the article explains more
        ranked.append((score, bool(in_title or in_keywords), page))
    ranked.sort(key=lambda entry: -entry[0])
    return ranked


# -- 5. Which of its sections? ----------------------------------------------------
_OPENING = re.compile(
    r"^(definicao|o problema|que problema|visao geral|para que serve|funcionamento|"
    r"dois problemas|tres medidas|o que e)"
)
_WORKING = re.compile(
    r"funciona|mensagens|etapas|passo|handshake|aprendizado|algoritmo|calcul"
)


def _is_closing(section: Section) -> bool:
    return normalize(section.title).startswith(_CLOSING)


def choose_sections(
    page: Page, concepts: list[list[str]], hits: list[Hit], category: str
) -> list[Section]:
    """Up to MAX_SECTIONS whole sections, in the order the article has them."""
    ranks: dict[str, float] = {}
    for rank, hit in enumerate(hits, 1):
        if hit.document_id == page.document_id:
            title = hit.text.split("\n", 1)[0].strip()
            ranks.setdefault(title, 1 / rank)
    scored = []
    for position, section in enumerate(page.sections):
        title = normalize(section.title)
        if normalize(section.title).startswith("perguntas de revisao"):
            continue
        applied = title.startswith("aplicacao no netatlas")
        if _is_closing(section) and not (applied and category == "pratica"):
            continue
        body = _padded(section.markdown)
        heading = _padded(section.title)
        score = ranks.get(section.title, 0.0)
        score += 1.5 * any(_named(c, heading) for c in concepts)
        if concepts:
            score += sum(_named(c, body) for c in concepts) / len(concepts)
        if position == 0:
            # The opening gives the context for the others.
            score += 2.0 if _OPENING.search(title) else 0.8
        if category in {"definicao", "comparacao", "estudo"}:
            score += 1.0 * bool(_OPENING.search(title))
        if category == "funcionamento":
            score += 1.5 * ("::: diagram" in section.markdown)
            score += 1.0 * bool(_WORKING.search(title))
        if category in {"plataforma", "pratica"}:
            score += 1.5 * title.startswith(("passo a passo", "aplicacao"))
        if category == "interpretacao":
            score += 2.0 * title.startswith("como interpretar")
        scored.append((score, position, section))
    limit = {"definicao": 2, "estudo": 1}.get(category, MAX_SECTIONS)
    best = sorted(scored, key=lambda s: (-s[0], s[1]))[:limit]
    return [section for _, _, section in sorted(best, key=lambda s: s[1])]


# -- 6. Definitions, comparisons and references ------------------------------------
def _glossary(concept: list[str]) -> dict[str, Any] | None:
    """The glossary entry whose term is one of the concept's variants."""
    wanted = [_padded(variant) for variant in concept]
    for variant in wanted:
        for entry in catalog.load_catalog()["glossary"]:
            term = re.sub(r"\s*\(.*\)", "", entry["term"])
            if variant in (_padded(term), _padded(entry["en"] or "")):
                return entry
    return None


def _definition_entry(
    question: str, concepts: list[list[str]]
) -> dict[str, Any] | None:
    """The most specific glossary entry for the question's subject."""
    found = _phrase_entries(question) or [e for e in map(_glossary, concepts) if e]
    if not found and len(concepts) == 1:  # "gateway" → "Gateway padrão"
        start = _padded(concepts[0][0])
        found = [
            entry
            for entry in catalog.load_catalog()["glossary"]
            if _padded(entry["term"]).startswith(start)
        ][:1]
    return max(found, key=lambda e: len(e["term"]), default=None)


def _definition(entry: dict[str, Any]) -> dict[str, Any]:
    return {
        "term": entry["term"],
        "text": entry["definition"],
        "route": entry["route"],
        "link": entry["link"],
    }


def _phrase_entries(question: str) -> list[dict[str, Any]]:
    """Glossary terms written in the question, longest first, without overlap."""
    text = _padded(question)
    names = sorted(
        (
            (_padded(name), entry)
            for entry in catalog.load_catalog()["glossary"]
            for name in (re.sub(r"\s*\(.*\)", "", entry["term"]), entry["en"] or "")
            if len(_padded(name)) > 3
        ),
        key=lambda pair: -len(pair[0]),
    )
    found: dict[int, dict[str, Any]] = {}
    for needle, entry in names:
        position = text.find(needle)
        if position >= 0:
            if entry not in found.values():
                found[position] = entry
            text = text.replace(needle, " " + "#" * (len(needle) - 2) + " ")
    return [found[position] for position in sorted(found)]


def _heads(concept: list[str], cell: str) -> bool:
    """Whether a header cell is the concept itself ("Circuitos", "TCP").

    A cell that only mentions it ("Exige vazão?") is a criterion, not a subject.
    """
    words = set(_padded(cell).split())
    return bool(words) and any(words <= set(_padded(v).split()) for v in concept)


def _tables(section: Section) -> list[str]:
    return re.findall(r"(?m)(?:^\|.*\|[ \t]*\n?)+", section.markdown)


def compare(question: str, concepts: list[list[str]]) -> dict[str, Any] | None:
    """A comparison table already written for the concepts, else definitions."""
    best: tuple[int, int, Page, Section, str] | None = None
    for page in pages().values():
        if page.kind == "help":
            continue
        for section in page.sections:
            for table in _tables(section):
                header = table.split("\n", 1)[0]
                cells = header.strip().strip("|").split("|")
                columns = {
                    index: next((i for i, c in enumerate(cells) if _heads(c_, c)), None)
                    for index, c_ in enumerate(concepts)
                }
                named = {column for column in columns.values() if column is not None}
                covered = sum(column is not None for column in columns.values())
                if len(named) < 2:
                    continue
                key = (covered, -len(cells))
                if best is None or key > (best[0], best[1]):
                    best = (covered, -len(cells), page, section, table.strip())
    if best is not None:
        _, _, page, section, table = best
        return {
            "markdown": table,
            "title": section.title,
            "source": {"title": page.title, "route": page.route},
            "items": [],
        }
    entries = _phrase_entries(question)
    if len(entries) < 2:
        entries = [e for e in map(_glossary, concepts) if e]
        entries = [e for i, e in enumerate(entries) if e not in entries[:i]]
    if len(entries) < 2:
        return None
    return {
        "markdown": None,
        "title": None,
        "source": None,
        "items": [_definition(entry) for entry in entries[:3]],
    }


def book_reference(hit: Hit) -> dict[str, Any]:
    """Where the book treats the subject: metadata and a short excerpt only."""
    from netatlas.atlas.cli import location

    return {
        "chunk_id": hit.chunk_id,
        "authors": hit.authors,
        "location": location(hit),
        "excerpt": hit.excerpt,
        "flags": hit.flags,
    }


def _related(page: Page | None, question: str) -> dict[str, list[dict[str, Any]]]:
    """Links declared by the page first, then the question's recommendations."""
    data = catalog.load_catalog()
    out = recommend(question)
    if page is None:
        return out
    known = {
        "articles": {a["id"]: a for a in data["articles"]},
        "protocols": {p["id"]: p for p in data["protocols"]},
        "labs": {lab["id"]: lab for lab in data["labs"]},
        "tools": {t["id"]: t for t in data["tools"]},
    }
    for key, items in known.items():
        declared = [
            {
                "title": items[i].get("title")
                or f"{items[i]['acronym']} — {items[i]['name']}",
                "route": items[i]["route"],
                "summary": items[i].get("summary"),
            }
            for i in page.item.get(key) or []
            if i in items
        ]
        # For tools the question's intent is more precise than the article's.
        merged = [*out[key], *declared] if key == "tools" else [*declared, *out[key]]
        unique = {item["route"]: item for item in reversed(merged)}
        ordered = [r for r in dict.fromkeys(item["route"] for item in merged)]
        out[key] = [unique[r] for r in ordered if r != page.route][:MAX_SECTIONS]
    return out


# -- 7. The whole answer -------------------------------------------------------------
NOT_FOUND = (
    "O Atlas não encontrou conteúdo que responda a esta pergunta. Tente o termo "
    "técnico, a sigla ou uma pergunta mais específica."
)
CLOSEST = (
    "Nenhum conteúdo do NetAtlas trata a pergunta com estes termos. Este é o mais "
    "próximo encontrado e pode não responder a ela por completo."
)
SIDE_BY_SIDE = (
    "O NetAtlas não tem uma comparação pronta entre estes assuntos: as definições "
    "do glossário aparecem lado a lado."
)


def compose(
    question: str,
    hits: list[Hit],
    *,
    page: dict[str, str] | None = None,
    category: str | None = None,
    semantic: bool = False,
) -> dict[str, Any]:
    """The structured answer; `page` is the content being read, if any.

    `semantic` tells that the hits come from the hybrid search. Then a question
    that names no known concept and is close in meaning to nothing is outside
    the base, whatever ordinary words it shares with it.
    """
    from netatlas.atlas.rag import fixed_reply

    category = category or classify(question)
    concepts = _concepts(question)
    value = measure(question)
    answer: dict[str, Any] = {
        "category": category,
        "category_label": LABELS[category],
        "answered": False,
        "notice": None,
        "subject": None,
        "summary": None,
        "definition": None,
        "facts": [],
        "sections": [],
        "diagram": None,
        "comparison": None,
        "measure": value,
        "references": [],
        "related": {"tools": [], "articles": [], "protocols": [], "labs": []},
    }
    if reply := fixed_reply(question):
        return {**answer, "notice": reply, "related": recommend(question)}
    known = any(len(c) > 1 for c in concepts) or bool(_phrase_entries(question))
    close = any(h.similarity is not None for h in hits)
    if semantic and not (known or close or page or category == "plataforma"):
        hits, concepts = [], []
    chosen, named = _choose_page(question, concepts, hits, category, page)
    if chosen is None:
        book = [h for h in hits if h.origin == "import" and _supported(h)]
        answer["references"] = [book_reference(h) for h in book[:MAX_REFERENCES]]
        answer["answered"] = category == "bibliografia" and bool(book)
        answer["notice"] = None if answer["answered"] else NOT_FOUND
        answer["related"] = recommend(question)
        return answer
    comparison = compare(question, concepts) if category == "comparacao" else None
    if comparison and comparison["source"]:
        chosen = pages()[comparison["source"]["route"]]
    book = [h for h in hits if h.origin == "import"]
    answer["references"] = [book_reference(h) for h in book[:MAX_REFERENCES]]
    answer["answered"] = True
    answer["notice"] = None if named else CLOSEST
    answer["subject"] = {
        "title": chosen.title,
        "route": chosen.route,
        "kind": chosen.kind,
        "level": chosen.item.get("level"),
    }
    answer["summary"] = chosen.item.get("summary")
    answer["related"] = _related(chosen, question)
    if category == "comparacao":
        answer["comparison"] = comparison
        if comparison:
            answer["notice"] = None if comparison["markdown"] else SIDE_BY_SIDE
    entry = _definition_entry(question, concepts)
    if entry and category not in {"comparacao", "plataforma"}:
        answer["definition"] = _definition(entry)
    if category == "bibliografia":
        return answer  # the references are the answer
    if category != "comparacao":  # the facts of one side would mislead
        answer["facts"] = _facts(chosen, concepts)
    if category != "comparacao" or answer["comparison"] is None:
        sections = choose_sections(chosen, concepts, hits, category)
        answer["sections"] = [
            {"title": s.title, "markdown": without_labs(s.markdown)} for s in sections
        ]
        answer["diagram"] = _other_diagram(chosen, sections)
    return answer


def _supported(hit: Hit) -> bool:
    return hit.coverage >= 0.5 or hit.similarity is not None


def _choose_page(
    question: str,
    concepts: list[list[str]],
    hits: list[Hit],
    category: str,
    page: dict[str, str] | None,
) -> tuple[Page | None, bool]:
    """The page, and whether the question names it (else it is only close)."""
    specific = [c for c in concepts if len(c) > 1] or _phrase_entries(question)
    if page and not specific:
        return pages().get(page["route"]), True  # "explique este conteúdo"
    if not concepts and category == "plataforma":
        return pages().get("#help/platform"), True
    ranked = rank_pages(question, concepts, hits, category)
    if not ranked:
        return None, False
    _, named, best = ranked[0]
    entry = _definition_entry(question, concepts)
    named = named or bool(entry and entry["link"] == best.route)
    supported = any(h.origin == "netatlas" and _supported(h) for h in hits)
    return (best if named or supported else None), named


def _facts(page: Page, concepts: list[list[str]]) -> list[dict[str, str]]:
    """Purpose, layer and ports, when the question names a protocol."""
    protocol = page if page.kind == "protocols" else None
    if protocol is None:
        for candidate in pages().values():
            if candidate.kind != "protocols":
                continue
            acronym = _padded(candidate.item["acronym"]).strip()
            if any(acronym == _padded(v).strip() for c in concepts for v in c):
                protocol = candidate
                break
    if protocol is None:
        return []
    return [
        {"label": label, "value": protocol.meta[key]}
        for key, label in _FACTS
        if protocol.meta.get(key)
    ]


def _other_diagram(page: Page, shown: list[Section]) -> str | None:
    """A diagram of the page that the chosen sections do not already include."""
    if any("::: diagram" in s.markdown for s in shown):
        return None
    for section in page.sections:
        match = re.search(r"(?m)^::: diagram .*$", section.markdown)
        if match:
            return match.group(0)
    return None
