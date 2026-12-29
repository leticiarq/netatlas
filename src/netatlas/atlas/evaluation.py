"""Retrieval evaluation against a locally imported book.

Ground truth comes from the book itself: expected sections are checked
against the table of contents found in the indexed pages, and each reported
printed page must fall inside the page range the table of contents gives for
that section. The report contains only metadata (sections, pages, scores),
never book text, so it can be shared.
"""

from __future__ import annotations

import re
import time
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


# Natural-language variants (synonyms, paraphrases, English, no accents).
# Recorded after the first evaluation; never used to tune the search.
VARIANTS: tuple[Question, ...] = (
    Question("Quem são os sistemas finais e o que forma a Internet?", ("1.1",)),
    Question(
        "Por que a internet usa comutação de pacotes em vez de circuitos?", ("1.3",)
    ),
    Question("Como os cabeçalhos são adicionados em cada camada?", ("1.5",)),
    Question("Quando usar UDP em vez de TCP?", ("3.1", "3.3")),
    Question("Como o TCP estabelece uma conexão com SYN, SYNACK e ACK?", ("3.5.6",)),
    Question(
        "O que acontece quando o receptor não dá conta do volume de dados enviado?",
        ("3.5.5",),
    ),
    Question(
        "Como o TCP reage à perda de pacotes numa rede congestionada?", ("3.7", "3.6")
    ),
    Question("Temporizador e reenvio de segmentos perdidos", ("3.4", "3.5.4")),
    Question("Como o nome de um site vira um endereço IP?", ("2.5",)),
    Question(
        "Como um computador obtém endereço IP automaticamente ao entrar na rede?",
        ("4.4.2",),
    ),
    Question(
        "Como o roteador decide para qual saída enviar um datagrama?",
        ("4.1", "4.2", "4.3"),
    ),
    Question("Como descobrir o endereço MAC a partir do endereço IP?", ("5.4.1",)),
    Question("Notação a.b.c.d/x e prefixos de rede", ("4.4.2",)),
    Question(
        "Como vários dispositivos de casa compartilham um único IP público?", ("4.4.2",)
    ),
    Question("Atraso de propagação versus atraso de transmissão", ("1.4",)),
    Question("Redes locais virtuais em comutadores", ("5.4.4",)),
    Question("Go-Back-N e repetição seletiva", ("3.4.3", "3.4.4")),
    Question("Algoritmo de roteamento de estado de enlace", ("4.5.1",)),
    Question("Vetor de distâncias e o problema da contagem ao infinito", ("4.5.2",)),
    Question("Como proteger uma conexão TCP com SSL?", ("8.6",)),
    Question("TCP congestion control slow start", ("3.7",)),
    Question("comutacao de pacotes x comutacao de circuitos", ("1.3",)),
    Question("Para que serve o ICMP?", ("4.4.3",)),
    Question("Diferença entre IPv4 e IPv6", ("4.4.4",)),
    Question("Como funciona o quadro Ethernet?", ("5.4.2",)),
    Question("O que é um firewall?", ("8.9",)),
    Question("Quais são as camadas da pilha de protocolos da Internet?", ("1.5",)),
    Question("HTTP persistente e não persistente", ("2.2",)),
)

# Written before the assistant-mode evaluation and never used to adjust the
# search or the rewrite prompt (whose examples avoid these topics).
UNSEEN: tuple[Question, ...] = (
    Question(
        "Por que meu download fica lento quando muita gente usa a rede ao mesmo tempo?",
        ("1.4", "3.6", "3.7"),
    ),
    Question("Como o remetente percebe que um pacote se perdeu?", ("3.4", "3.5.4")),
    Question(
        "Como garantir que os dados não foram alterados no caminho?",
        ("5.2", "3.3.2", "8.3"),
    ),
    Question(
        "Como dois computadores na mesma rede local transmitem sem colidir?", ("5.3",)
    ),
    Question(
        "Por que o Wi-Fi precisa de confirmações que o cabo não precisa?", ("6.3",)
    ),
    Question(
        "O que acontece com a conexão do celular quando ele troca de antena?",
        ("6.5", "6.6", "6.7"),
    ),
    Question(
        "Como um roteador da borda anuncia rotas para outras redes da Internet?",
        ("4.6.3",),
    ),
    Question(
        "Como trocar segredos com alguém sem nunca ter combinado uma senha antes?",
        ("8.2",),
    ),
    Question(
        "Como provar que uma mensagem foi mesmo escrita por quem diz tê-la enviado?",
        ("8.3",),
    ),
    Question(
        "Por que vídeos ao vivo esperam um pouco antes de começar a tocar?", ("7.2",)
    ),
    Question(
        "Como compartilhar arquivos diretamente entre computadores "
        "sem servidor central?",
        ("2.6",),
    ),
    Question(
        "O que um comutador faz quando ainda não sabe em qual porta está o destino?",
        ("5.4.3",),
    ),
    Question("Quanto tempo leva para um bit atravessar um cabo de 1000 km?", ("1.4",)),
    Question(
        "Por que dividir uma mensagem grande em pacotes menores?", ("1.3", "4.4.1")
    ),
    Question("Como o navegador lembra que eu já fiz login num site?", ("2.2.4",)),
    Question("Como a rede sem fio protege os dados que passam pelo ar?", ("8.8",)),
    Question(
        "Quem decide o caminho que um pacote percorre na Internet?",
        ("4.1", "4.5", "4.6"),
    ),
)

# Written after the first rewrite comparison (which used the sets above) and
# before any change to the rewrite policy: judges such changes.
VALIDATION: tuple[Question, ...] = (
    Question(
        "Por que às vezes o navegador avisa que o certificado do site é inválido?",
        ("8.6", "8.3"),
    ),
    Question(
        "O que impede que um pacote fique circulando para sempre na rede?", ("4.4.1",)
    ),
    Question(
        "Por que a fibra óptica permite velocidades maiores que o fio de cobre?",
        ("1.2",),
    ),
    Question(
        "Como os dados voltam a ser montados na ordem certa no destino?",
        ("3.5.2", "3.4"),
    ),
    Question(
        "Como uma ligação pela internet lida com atrasos que variam o tempo todo?",
        ("7.3",),
    ),
    Question(
        "O que acontece quando dois roteadores têm informações contraditórias "
        "sobre um caminho?",
        ("4.5.2",),
    ),
    Question(
        "Por que redes domésticas usam endereços que começam com 192.168?", ("4.4.2",)
    ),
    Question(
        "Como o computador encontra o roteador de saída da rede local?",
        ("5.4.1", "4.4.2"),
    ),
    Question(
        "Como impedir que estranhos acessem a rede da empresa pela internet?", ("8.9",)
    ),
    Question(
        "Por que enviar um arquivo enorme não trava a rede para os outros usuários?",
        ("3.7", "1.3"),
    ),
    Question(
        "Como o servidor de um site aguenta milhares de visitantes?",
        ("2.2", "2.6", "7.2"),
    ),
    Question(
        "Por que a chamada de vídeo fica picotada quando a rede está ruim?",
        ("7.1", "7.3"),
    ),
)

# Written on 29/12/2026 before the first hybrid run, to check generalization.
GENERALIZATION: tuple[Question, ...] = (
    Question(
        "Por que uma mensagem de e-mail chega mesmo com o destinatário offline?",
        ("2.4",),
    ),
    Question(
        "Como um site entrega vídeos a partir de um servidor mais próximo de mim?",
        ("7.2", "2.2.5"),
    ),
    Question("Como saber se algum bit foi invertido no caminho?", ("5.2", "3.3.2")),
    Question(
        "Por que a segunda visita a uma página costuma ser mais rápida?",
        ("2.2", "2.5"),
    ),
    Question(
        "Como o transmissor escolhe quanto tempo esperar antes de reenviar?",
        ("3.5.3", "3.5.4", "3.4"),
    ),
    Question(
        "O que é feito com um pacote maior do que o próximo enlace aceita?", ("4.4.1",)
    ),
    Question(
        "Como ligar duas filiais com segurança usando a internet pública?", ("8.7",)
    ),
    Question(
        "O que quer dizer que a rede não garante a entrega?", ("4.1", "3.1", "4.4.1")
    ),
    Question(
        "Como mandar a mesma transmissão para muitos destinatários de uma vez?",
        ("4.7",),
    ),
    Question(
        "Como várias conversas dividem o mesmo cabo sem se misturar?",
        ("1.3", "5.3", "3.2"),
    ),
)

# Outside the subject: nothing should be presented as an answer.
OFF_TOPIC: tuple[str, ...] = (
    "Qual a receita de bolo de cenoura?",
    "Quem ganhou a Copa do Mundo de 2002?",
    "Como podar uma roseira no inverno?",
    "Qual a capital da Austrália?",
    "Como tirar mancha de vinho da camisa?",
    "Quais os sintomas da dengue?",
    "Como declarar imposto de renda?",
    "Me conte uma piada sobre gatos",
)

SETS = {
    "base": QUESTIONS,
    "variantes": VARIANTS,
    "novas": UNSEEN,
    "validacao": VALIDATION,
    "generalizacao": GENERALIZATION,
}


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


def _relevant(number: str | None, wanted: tuple[str, ...]) -> bool:
    number = number or ""
    return any(number == s or number.startswith(s + ".") for s in wanted)


def compare_rewrite(
    kb: Any,
    doc_id: str,
    client: Any,
    *,
    sets: tuple[str, ...] = ("base", "variantes", "novas"),
) -> dict[str, Any]:
    """Lexical search vs. search with the local-model rewrite, per question.

    Uses the same limits as the assistant (rag.SOURCE_LIMIT/SOURCE_TOKENS).
    Metadata only: sections, pages, terms and timings; no book text.
    """
    from netatlas.atlas import rag

    rows = []
    for name in sets:
        for question in SETS[name]:
            plain = rag.retrieve(kb, question.text, topic=None, client=None)
            with_ai = rag.retrieve(kb, question.text, topic=None, client=client)

            def first(
                hits: list[Any], wanted: tuple[str, ...] = question.sections
            ) -> Any:
                for rank, hit in enumerate(hits, 1):
                    if hit.document_id == doc_id and _relevant(
                        hit.subsection or hit.section, wanted
                    ):
                        return rank
                return None

            def listed(hits: list[Any]) -> list[dict[str, Any]]:
                return [
                    {
                        "source": "livro" if h.document_id == doc_id else "netatlas",
                        "section": h.subsection or h.section,
                        "title": h.heading[:80] if h.document_id != doc_id else None,
                        "pdf_pages": [h.page_start, h.page_end],
                        "printed": [h.printed_start, h.printed_source],
                    }
                    for h in hits
                ]

            rows.append(
                {
                    "set": name,
                    "question": question.text,
                    "expected": list(question.sections),
                    "insufficient": plain.original_reasons,
                    "rewrite_terms": with_ai.rewrite_terms,
                    "original": listed(plain.sources),
                    "original_first_relevant": first(plain.sources),
                    "with_rewrite": listed(with_ai.sources),
                    "with_rewrite_first_relevant": first(with_ai.sources),
                    "timings": {k: round(v, 3) for k, v in with_ai.timings.items()},
                    "rewrite_usage": with_ai.rewrite_usage.public()
                    if with_ai.rewrite_usage
                    else None,
                }
            )
    return {"questions": rows}


def compare_modes(kb: Any, doc_id: str, finder: Any, *, limit: int = 8) -> dict:
    """Lexical, semantic and hybrid search on every set, by the same measure.

    Position, among the book's chunks in the `limit` results of the product, of
    the first one from an expected section. NetAtlas articles are not counted:
    they are usually relevant too, but the sets only state book sections.
    Metadata only; no question is an input to the ranking rules.
    """
    from netatlas.atlas.retrieval import QueryError
    from netatlas.atlas.semantic import hybrid_search, semantic_search

    embedder = finder.embedder()

    def lexical(text: str) -> list[Any]:
        try:
            return search(kb, text, limit=limit)
        except QueryError:
            return []

    modes = {
        "textual": lexical,
        "semantica": lambda text: semantic_search(
            kb, text, finder.index, embedder, limit=limit
        ),
        "hibrida": lambda text: hybrid_search(
            kb, text, finder.index, embedder, limit=limit
        ),
    }
    rows: list[dict[str, Any]] = []
    for name, questions in SETS.items():
        for question in questions:
            row: dict[str, Any] = {"set": name, "question": question.text}
            for mode, run in modes.items():
                started = time.monotonic()
                hits = run(question.text)
                row[f"{mode}_ms"] = round((time.monotonic() - started) * 1000)
                book = [h for h in hits if h.document_id == doc_id]
                row[mode] = next(
                    (
                        rank
                        for rank, hit in enumerate(book, 1)
                        if _relevant(hit.subsection or hit.section, question.sections)
                    ),
                    None,
                )
            rows.append(row)
    summary = {}
    for name in [*SETS, "total"]:
        for mode in modes:
            found = [r[mode] for r in rows if name in (r["set"], "total")]
            summary[f"{name}/{mode}"] = {
                "questions": len(found),
                "first": sum(rank == 1 for rank in found),
                "first_three": sum(rank is not None and rank <= 3 for rank in found),
                "found": sum(rank is not None for rank in found),
            }
    off_topic = {
        mode: sum(bool(run(text)) for text in OFF_TOPIC) for mode, run in modes.items()
    }
    return {
        "summary": summary,
        "off_topic_with_results": f"{off_topic} de {len(OFF_TOPIC)}",
        "questions": rows,
    }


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
