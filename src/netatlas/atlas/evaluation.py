"""Retrieval evaluation against a locally imported book.

Ground truth comes from the book itself: expected sections are checked
against the table of contents found in the indexed pages, and each reported
printed page must fall inside the page range the table of contents gives for
that section. The report contains only metadata (sections, pages, scores),
never book text, so it can be shared.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from netatlas.atlas.retrieval import search

_TOC_LINE = re.compile(r"^(\d{1,2}(?:\.\d{1,2}){1,2})\s+.+?\s(\d{1,4})$")


@dataclass(frozen=True)
class Question:
    text: str
    sections: tuple[str, ...]  # any section whose number starts with these


QUESTIONS: tuple[Question, ...] = (
    Question("O que é uma rede de computadores?", ("1.1",)),
    Question("O que é comutação de pacotes?", ("1.3",)),
    Question("O que é encapsulamento?", ("1.5",)),
    Question("Qual a diferença entre TCP e UDP?", ("3.1", "3.3", "3.5")),
    Question("Como funciona o three-way handshake?", ("3.5.6",)),
    Question(
        "Qual a diferença entre controle de fluxo e congestionamento?",
        ("3.5.5", "3.6", "3.7"),
    ),
    Question("O que é retransmissão?", ("3.4", "3.5.4")),
    Question("Como funciona o DNS?", ("2.5",)),
    Question("Qual a finalidade do DHCP?", ("4.4.2",)),
    Question("O que é uma tabela de roteamento?", ("4.1", "4.2", "4.3")),
    Question("Como funciona ARP?", ("5.4.1",)),
    Question("O que é CIDR?", ("4.4.2",)),
    Question("O que é NAT?", ("4.4.2",)),
    Question("Qual a diferença entre latência e throughput?", ("1.4",)),
    Question("Como funciona uma VLAN?", ("5.4.4",)),
    Question("O que é uma janela deslizante?", ("3.4.3", "3.4.4")),
    Question("Como funciona o algoritmo de Dijkstra?", ("4.5.1",)),
    Question("Como funciona Bellman-Ford?", ("4.5.2",)),
    Question("Qual a finalidade do TLS?", ("8.6",)),
)


def table_of_contents(kb: Any, doc_id: str) -> dict[str, int]:
    """Section number → printed start page, read from the book's own TOC pages."""
    toc: dict[str, int] = {}
    for info in kb.pages(doc_id):
        if info["status"] not in {"ok", "sparse"}:
            continue
        text = kb.page_text(doc_id, info["page"])
        lines = [line.strip() for line in text.splitlines()]
        entries = [m for m in map(_TOC_LINE.match, lines) if m]
        if len(entries) < 6:
            continue  # not a table-of-contents page
        for match in entries:
            toc.setdefault(match.group(1), int(match.group(2)))
    return toc


def _key(number: str) -> tuple[int, ...]:
    return tuple(int(part) for part in number.split("."))


def section_range(toc: dict[str, int], number: str) -> tuple[int, int] | None:
    """Printed page range of a section: from its start to the next entry's start."""
    if number not in toc:
        return None
    ordered = sorted(toc, key=_key)
    start = toc[number]
    later = [toc[n] for n in ordered[ordered.index(number) + 1 :] if toc[n] >= start]
    return start, (min(later) if later else start + 60)


def evaluate(
    kb: Any, doc_id: str, *, limit: int = 6, token_budget: int = 2400
) -> dict[str, Any]:
    toc = table_of_contents(kb, doc_id)
    detected = {c["subsection"] or c["section"] for c in kb.chunks(doc_id)}
    detected.discard(None)
    toc_sections = {n for n in toc if n.count(".") >= 1}
    report: dict[str, Any] = {
        "toc_sections": len(toc_sections),
        "sections_detected_in_body": len(detected),
        "toc_sections_found_in_body": len(toc_sections & detected),
        "questions": [],
    }
    totals = {"top1": 0, "hit3": 0, "hit6": 0, "pages_checked": 0, "pages_ok": 0}
    for question in QUESTIONS:
        hits = search(kb, question.text, limit=limit, token_budget=token_budget)
        book = [h for h in hits if h.document_id == doc_id]

        def relevant(hit: Any, wanted: tuple[str, ...] = question.sections) -> bool:
            number = hit.subsection or hit.section or ""
            return any(number == s or number.startswith(s + ".") for s in wanted)

        ranks = [
            i + 1 for i, h in enumerate(hits) if h.document_id == doc_id and relevant(h)
        ]
        page_checks = []
        for hit in book:
            number = hit.subsection or hit.section
            bounds = section_range(toc, number) if number else None
            if bounds and hit.printed_start is not None:
                inside = bounds[0] <= hit.printed_start <= bounds[1]
                page_checks.append(inside)
        totals["top1"] += bool(ranks and ranks[0] == 1)
        totals["hit3"] += bool(ranks and ranks[0] <= 3)
        totals["hit6"] += bool(ranks)
        totals["pages_checked"] += len(page_checks)
        totals["pages_ok"] += sum(page_checks)
        report["questions"].append(
            {
                "question": question.text,
                "expected": list(question.sections),
                "expected_in_toc": [s for s in question.sections if s in toc],
                "results": [
                    {
                        "source": "livro" if h.document_id == doc_id else h.category,
                        "section": h.subsection or h.section,
                        "pdf_pages": [h.page_start, h.page_end],
                        "printed": [h.printed_start, h.printed_end],
                        "printed_source": h.printed_source,
                        "relevant": relevant(h) if h.document_id == doc_id else None,
                        "flags": h.flags,
                        "tokens": h.tokens,
                    }
                    for h in hits
                ],
                "first_relevant_rank": ranks[0] if ranks else None,
                "book_precision": round(sum(map(relevant, book)) / len(book), 2)
                if book
                else None,
                "context_tokens": sum(h.tokens for h in hits),
                "page_checks": f"{sum(page_checks)}/{len(page_checks)}",
            }
        )
    count = len(QUESTIONS)
    report["summary"] = {
        "questions": count,
        "relevant_at_1": f"{totals['top1']}/{count}",
        "relevant_at_3": f"{totals['hit3']}/{count}",
        "relevant_at_6": f"{totals['hit6']}/{count}",
        "printed_pages_within_toc_range": (
            f"{totals['pages_ok']}/{totals['pages_checked']}"
        ),
    }
    return report


def structure_report(kb: Any, doc_id: str) -> dict[str, Any]:
    """Sections as found in the body, checked against the (complementary) TOC.

    The body's numbered headings are the reference. The TOC only flags
    inconsistencies; its pages are never copied into the body's references.
    Printed pages keep their source: verified, inferred or None (unavailable).
    """
    toc = table_of_contents(kb, doc_id)
    sections: list[dict[str, Any]] = []
    seen: set[str] = set()
    for chunk in kb.chunks(doc_id):
        number = chunk["subsection"] or chunk["section"]
        if not number or number in seen:
            continue
        seen.add(number)
        sections.append(
            {
                "number": number,
                "title": chunk["subsection_title"] or chunk["section_title"],
                "pdf_page": chunk["page_start"],
                "printed_page": chunk["printed_start"],
                "printed_source": chunk["printed_source"],
                "toc_page": toc.get(number),
            }
        )

    gaps = []
    last_child: dict[str, int] = {}
    earlier: set[str] = set()

    for entry in sections:
        parent, _, last = entry["number"].rpartition(".")
        index = int(last)
        previous = last_child.get(parent)
        if previous is None and parent in earlier:
            previous = 0  # the parent heading exists: numbering starts at .1
        if previous is not None and index > previous + 1:
            missing = [f"{parent}.{n}" for n in range(previous + 1, index)]
            gaps.append(
                {
                    "after": f"{parent}.{previous}" if previous else parent,
                    "missing": missing[0]
                    if len(missing) == 1
                    else f"{missing[0]}–{missing[-1]}",
                    "next": entry["number"],
                }
            )
        last_child[parent] = max(index, previous or 0)
        earlier.add(entry["number"])

    toc_chapters = {n.split(".")[0] for n in toc}
    out_of_order, highest = [], 0
    for number in sorted(toc, key=_key):
        if toc[number] < highest:
            out_of_order.append(number)
        else:
            highest = toc[number]
    mismatches = [
        {
            "number": s["number"],
            "body": s["printed_page"],
            "toc": s["toc_page"],
            "printed_source": s["printed_source"],
        }
        for s in sections
        if s["printed_page"] is not None
        and s["toc_page"] is not None
        and abs(s["printed_page"] - s["toc_page"]) > 1
    ]
    sources = [s["printed_source"] for s in sections]
    return {
        "sections": sections,
        "summary": {
            "sections_in_body": len(sections),
            "toc_entries": len(toc),
            "printed_verified": sources.count("verified"),
            "printed_inferred": sources.count("inferred"),
            "printed_unavailable": sources.count(None),
        },
        "gaps": gaps,
        "toc_only": sorted(set(toc) - seen, key=_key),
        "body_only": sorted(
            (n for n in seen - set(toc) if n.split(".")[0] in toc_chapters), key=_key
        ),
        "page_mismatch": mismatches,
        "toc_out_of_order": out_of_order,
    }
