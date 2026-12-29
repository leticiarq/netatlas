import json

import pytest

from netatlas.atlas import retrieval
from netatlas.atlas.documents import KnowledgeBase
from netatlas.atlas.retrieval import (
    QueryError,
    SearchFilters,
    analyze_question,
    fts_query,
    plain_excerpt,
    search,
)


def add_doc(
    kb,
    doc_id,
    title,
    chunks,
    *,
    priority=50,
    category="livro",
    enabled=True,
    origin="import",
):
    """Insert an already-indexed synthetic document directly (no PDF needed)."""
    with kb._connect() as db:
        db.execute(
            "INSERT INTO documents (id, sha256, kind, origin, title, authors, "
            "edition, language, category, priority, enabled, status, size_bytes, "
            "page_count, pages_done, chunk_count, imported_at, updated_at) VALUES "
            "(?, ?, 'pdf', ?, ?, '[\"Autora\"]', '6ª', 'pt-BR', ?, ?, ?, 'indexed', "
            "1, 10, 10, ?, '2026-12-28', '2026-12-28')",
            (
                doc_id,
                doc_id,
                origin,
                title,
                category,
                priority,
                int(enabled),
                len(chunks),
            ),  # fmt: skip
        )
        for ordinal, chunk in enumerate(chunks):
            db.execute(
                "INSERT INTO chunks (document_id, ordinal, heading, text, tokens, "
                "page_start, page_end, printed_start, printed_end, printed_source, "
                "chapter, chapter_title, section, section_title, subsection, "
                "subsection_title, flags) VALUES "
                "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    doc_id, ordinal, chunk.get("heading", ""), chunk["text"],
                    len(chunk["text"]) // 3, chunk.get("page"), chunk.get("page"),
                    chunk.get("printed"), chunk.get("printed"),
                    "verified" if chunk.get("printed") else None,
                    chunk.get("chapter"), None, chunk.get("section"), None, None,
                    None, json.dumps(chunk.get("flags", [])),
                ),
            )  # fmt: skip


BOOK = "a" * 32
NOTES = "b" * 32


@pytest.fixture
def kb(tmp_path):
    return build_kb(tmp_path)


def build_kb(tmp_path):
    """Synthetic book and NetAtlas note (also used by the RAG tests)."""
    kb = KnowledgeBase(tmp_path / "kb")
    add_doc(
        kb,
        BOOK,
        "Livro de redes",
        [
            {
                "text": "O TCP provê controle de fluxo: o destinatário anuncia a "
                "janela de recepção (rwnd) e o remetente não envia além dela.",
                "heading": "3.5.5 Controle de fluxo",
                "page": 210,
                "printed": 186,
                "chapter": 3,
                "section": "3.5",
            },
            {
                "text": "O controle de congestionamento do TCP ajusta a janela de "
                "congestionamento (cwnd) conforme perdas na rede.",
                "heading": "3.7 Controle de congestionamento no TCP",
                "page": 230,
                "printed": 206,
                "chapter": 3,
                "section": "3.7",
            },
            {
                "text": "O ARP resolve endereços IP em endereços MAC dentro da "
                "mesma sub-rede, usando consultas em broadcast.",
                "heading": "5.4.1 Endereçamento na camada de enlace e ARP",
                "page": 370,
                "printed": 346,
                "chapter": 5,
                "section": "5.4",
                "flags": ["ocr", "figure"],
            },
            {
                "text": "A apresentação de três vias estabelece a conexão TCP com "
                "segmentos SYN, SYNACK e ACK.",
                "heading": "3.5.6 Gerenciamento da conexão TCP",
                "page": 215,
                "printed": 191,
                "chapter": 3,
                "section": "3.5",
            },
            {
                "text": "Roteadores consultam a tabela de repasse para decidir a "
                "interface de saída de cada datagrama.",
                "page": 250,
                "printed": 226,
                "chapter": 4,
                "section": "4.1",
            },
        ],  # fmt: skip
        priority=100,
    )
    add_doc(
        kb,
        NOTES,
        "Artigo NetAtlas",
        [
            {
                "text": "Controle de fluxo protege o receptor; controle de "
                "congestionamento protege a rede.",
                "heading": "Controle de fluxo e congestionamento",
            }
        ],
        priority=40,
        category="netatlas",
        origin="netatlas",
    )
    return kb


def test_question_analysis_drops_question_words_and_finds_concepts():
    concepts = analyze_question(
        "Qual a diferença entre controle de fluxo e congestionamento?"
    )
    joined = [" | ".join(c) for c in concepts]
    assert any("controle de fluxo" in c and "flow control" in c for c in joined)
    assert any("congestionamento" in c for c in joined)
    assert not any(c in {"qual", "diferenca", "entre"} for c in joined)


def test_synonyms_cover_portuguese_translation_of_the_book():
    concepts = analyze_question("Como funciona o three-way handshake?")
    variants = {v for c in concepts for v in c}
    assert "apresentacao de tres vias" in variants


def test_acronyms_expand_to_full_names():
    variants = {v for c in analyze_question("O que é DHCP?") for v in c}
    assert "dhcp" in variants and any("configuracao dinamica" in v for v in variants)


def test_fts_query_quotes_every_term_against_syntax_injection():
    query = fts_query([['tcp" OR text:*', "near(a b)"]])
    assert query.count('"') % 2 == 0
    assert "OR text:*" not in query.replace('""', "")


@pytest.mark.parametrize("bad", ["", "   ", "x" * 501, "\x00abc"])
def test_invalid_questions_are_rejected(bad):
    with pytest.raises(QueryError):
        analyze_question(bad)


def test_question_without_searchable_terms_is_rejected():
    with pytest.raises(QueryError, match="termos"):
        analyze_question("o que é isso?")


def test_flow_vs_congestion_returns_both_sections_with_metadata(kb):
    hits = search(kb, "Qual a diferença entre controle de fluxo e congestionamento?")
    sections = [h.section for h in hits if h.document_id == BOOK]
    assert sections[:2] in (["3.5", "3.7"], ["3.7", "3.5"])
    first = hits[0]
    assert first.printed_start is not None and first.printed_source == "verified"
    assert first.document_title and first.authors == ["Autora"]


def test_portuguese_book_vocabulary_is_found_from_english_terms(kb):
    hits = search(kb, "three-way handshake")
    assert hits[0].page_start == 215


def test_plural_and_accent_variations_match(kb):
    assert search(kb, "roteador tabela")[0].page_start == 250
    assert search(kb, "recepcao")[0].page_start == 210


def test_priority_prefers_the_book_when_relevance_is_similar(kb):
    hits = search(kb, "controle de fluxo")
    assert hits[0].document_id == BOOK


def test_filters_by_document_chapter_and_category(kb):
    only_notes = search(
        kb, "controle de fluxo", filters=SearchFilters(category="netatlas")
    )
    assert {h.document_id for h in only_notes} == {NOTES}
    chapter5 = search(kb, "ARP TCP", filters=SearchFilters(chapter=5))
    assert {h.chapter for h in chapter5} == {5}
    by_doc = search(kb, "controle", filters=SearchFilters(document_ids=[NOTES]))
    assert {h.document_id for h in by_doc} == {NOTES}


def test_disabled_documents_are_not_searched(kb):
    kb.set_enabled(BOOK, False)
    assert all(h.document_id != BOOK for h in search(kb, "controle de fluxo"))


def test_index_and_bibliography_chunks_are_not_returned(kb):
    add_doc(
        kb,
        "c" * 32,
        "Livro com índice",
        [
            {
                "text": "ARP, 346. ARP, tabela, 347. ARP, consulta, 348.",
                "page": 640,
                "flags": ["navigation"],
            },
            {
                "text": "RFC 826. PLUMMER. Ethernet Address Resolution Protocol (ARP).",
                "page": 620,
                "flags": ["bibliography"],
            },
        ],  # fmt: skip
        priority=100,
    )
    hits = search(kb, "Como funciona o ARP?")
    assert hits and all(h.page_start not in (620, 640) for h in hits)


@pytest.mark.parametrize(
    "question",
    ["Qual a finalidade do ARP?", "Qual o objetivo do ARP?", "Para que serve o ARP?"],
)
def test_question_framing_words_are_not_required_terms(question):
    assert analyze_question(question) == analyze_question("ARP")


def test_imported_book_keeps_most_slots_over_many_short_notes(kb):
    # Many short NetAtlas notes match strongly; filler keeps BM25 realistic.
    add_doc(
        kb,
        "d" * 32,
        "Notas curtas",
        [{"text": f"Nota {n}: apresentação de três vias."} for n in range(80)]
        + [{"text": f"Assunto sem relação número {n}."} for n in range(400)],
        priority=40,
        category="netatlas",
        origin="netatlas",
    )
    hits = search(kb, "Como funciona o three-way handshake?")
    # The fixture book has one matching chunk: it is kept, notes fill the rest.
    assert any(h.document_id == BOOK for h in hits)
    add_doc(
        kb,
        "e" * 32,
        "Outro livro",
        [
            {"text": f"O TCP usa a apresentação de três vias. {topic}", "page": 200 + n}
            for n, topic in enumerate(
                [
                    "O cliente envia um segmento SYN com número de sequência inicial.",
                    "O servidor aloca buffers e responde com SYNACK.",
                    "O cliente confirma com ACK e pode levar dados na carga útil.",
                    "Ataques de inundação SYN exploram conexões semiabertas.",
                    "O encerramento usa segmentos FIN em cada direção.",
                ]
            )
        ],  # fmt: skip
        priority=100,
    )
    hits = search(kb, "Como funciona o three-way handshake?")
    assert sum(h.origin == "netatlas" for h in hits) <= 2
    assert sum(h.document_id == "e" * 32 for h in hits) >= 3


TOPICS = [
    "máscaras de comprimento variável economizam endereços.",
    "a maior sub-rede é alocada primeiro.",
    "cada enlace ponto a ponto usa um /30.",
    "o planejamento começa pela contagem de hosts.",
    "prefixos maiores geram redes menores.",
    "o broadcast de cada sub-rede é reservado.",
    "agregação de rotas reduz tabelas.",
    "o gateway costuma ser o primeiro host.",
    "sobreposição de blocos causa conflitos.",
    "documentar o plano evita erros.",
    "endereços de rede não são atribuídos a hosts.",
    "o cálculo usa potências de dois.",
]


def test_netatlas_content_fills_the_results_when_books_have_nothing(kb):
    for n in range(4):
        add_doc(
            kb,
            f"{n}" * 32,
            f"Artigo {n}",
            [{"text": f"VLSM {n}-{m}: " + TOPICS[(n * 3 + m) % len(TOPICS)]}
             for m in range(3)],
            priority=60,
            category="netatlas",
            origin="netatlas",
        )  # fmt: skip
    hits = search(kb, "VLSM")
    assert len(hits) == 6
    # Diversity: at most two chunks of the same NetAtlas document.
    assert (
        max(
            sum(h.document_id == d for h in hits) for d in {h.document_id for h in hits}
        )
        <= 2
    )


def test_a_clearly_more_relevant_netatlas_item_beats_a_weak_book_match(kb):
    add_doc(
        kb,
        "9" * 32,
        "Artigo de QUIC",
        [{"text": "O QUIC roda sobre UDP e integra o TLS 1.3 ao transporte; "
          "o QUIC reduz a latência de estabelecimento de conexão."}],
        priority=60,
        category="netatlas",
        origin="netatlas",
    )  # fmt: skip
    hits = search(kb, "QUIC e TLS 1.3")
    assert hits[0].document_id == "9" * 32
    # Book chunks that do not cover the question's concepts are not included.
    assert all(h.document_id != BOOK for h in hits)


def test_weak_matches_far_below_the_best_are_dropped(kb):
    hits = search(kb, "controle de fluxo janela de recepção")
    best = hits[0].score
    assert all(h.score >= 0.25 * best for h in hits)


def test_no_results_returns_empty_list(kb):
    assert search(kb, "fibra óptica monomodo") == []


def test_excerpt_is_short_with_safe_highlight_segments(kb):
    hit = search(kb, "ARP")[0]
    text = "".join(segment["text"] for segment in hit.excerpt)
    assert len(text) <= 320
    assert any(s["match"] and s["text"].lower() == "arp" for s in hit.excerpt)
    assert "figure" in hit.flags


def test_limit_and_token_budget_are_respected(kb):
    hits = search(kb, "TCP controle janela", limit=2)
    assert len(hits) <= 2
    small = search(kb, "TCP controle janela", limit=6, token_budget=50)
    assert sum(h.tokens for h in small) <= 50 or len(small) == 1


def test_overlapping_chunks_of_the_same_pages_are_deduplicated(kb):
    add_doc(
        kb,
        "c" * 32,
        "Cópia",
        [
            {
                "text": "O ARP resolve endereços IP em MAC na sub-rede. Parte 1.",
                "page": 1,
            },
            {
                "text": "O ARP resolve endereços IP em MAC na sub-rede. Parte 1.",
                "page": 1,
            },
        ],
    )
    hits = search(kb, "ARP resolve", filters=SearchFilters(document_ids=["c" * 32]))
    assert len(hits) == 1


def test_search_uses_bound_parameters(kb, monkeypatch):
    # A hostile question reaches SQLite only as a bound MATCH parameter.
    assert search(kb, "'); DROP TABLE chunks; --") == []
    assert kb.check_index()["chunks"] > 0


def test_retrieval_module_does_not_import_network_or_model_code():
    source = retrieval.__loader__.get_source(retrieval.__name__)
    assert "httpx" not in source and "socket" not in source


def test_exercises_rank_below_explanations_of_the_same_topic(kb):
    add_doc(
        kb,
        "f" * 32,
        "Livro com exercícios",
        [
            {
                "text": "R7. Controle de fluxo: compare controle de fluxo e janela "
                "de recepção (rwnd) no controle de fluxo do TCP.",
                "page": 240,
                "flags": ["exercise"],
            },
        ],  # fmt: skip
        priority=100,
    )
    hits = search(kb, "controle de fluxo janela de recepção")
    assert "exercise" not in hits[0].flags
    assert any("exercise" in h.flags for h in hits)


def test_different_chunks_of_the_same_page_are_both_kept(kb):
    add_doc(
        kb,
        "c" * 32,
        "Livro denso",
        [
            {
                "text": "Etapa 1. O cliente envia um segmento SYN ao servidor, "
                "iniciando a apresentação de três vias.",
                "page": 210,
            },
            {
                "text": "Etapa 3. Ao receber o SYNACK, o cliente envia o ACK e "
                "conclui a apresentação de três vias.",
                "page": 210,
            },
        ],  # fmt: skip
    )
    hits = search(
        kb, "apresentação de três vias", filters=SearchFilters(document_ids=["c" * 32])
    )
    assert len(hits) == 2


@pytest.mark.parametrize(
    "raw, plain",
    [
        ("O **\x02NAT\x03** (*rede*) usa `ip`", "O \x02NAT\x03 (rede) usa ip"),
        ("Ver [ARP e \x02NDP\x03](#learning/x/arp-e-ndp).", "Ver ARP e \x02NDP\x03."),
        ("…arning/x/arp) e _ênfase_", "…arning/x/arp) e ênfase"),
        ("snake_case_x, 2**32 e _dmarc", "snake_case_x, 2**32 e _dmarc"),
        ("### Título\n> nota\n| a | b |\n| --- | --- |", "Título nota a · b"),
        ("texto **cortado…", "texto cortado…"),
    ],
)
def test_netatlas_excerpts_show_no_markdown_marks(raw, plain):
    assert plain_excerpt(raw) == plain


def test_book_excerpts_are_kept_as_extracted(kb):
    hit = next(h for h in search(kb, "ARP") if h.origin == "import")
    assert "".join(s["text"] for s in hit.excerpt)
