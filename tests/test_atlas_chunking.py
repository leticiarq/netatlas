from netatlas.atlas.chunking import (
    Page,
    chunk_markdown,
    chunk_pages,
    estimate_tokens,
    normalize_page,
)

PARA = (
    "O remetente mantém uma variável chamada janela de recepção, que indica "
    "quanto espaço livre existe no buffer do destinatário. "
)


def page(number, text, printed=None, source=None, method="ocr"):
    return Page(number, text, printed, source, method)


def test_running_headers_are_removed_but_body_kept():
    text = (
        "226 * REDES DE COMPUTADORES E 4 INTERNET\n\n"
        "Cada roteador tem uma tabela de repasse.\n"
    )
    assert normalize_page(text).strip() == "Cada roteador tem uma tabela de repasse."
    odd = "CAMADA DE TRANSPORTE + 1 59\n3.4.2 Protocolos com paralelismo\n"
    assert normalize_page(odd).strip() == "3.4.2 Protocolos com paralelismo"


def test_ligatures_and_spacing_are_normalized_without_losing_symbols():
    text = "eﬁciência   de α ≤ 0,125 e β = 0,25 → RTT"
    assert normalize_page(text) == "eficiência de α ≤ 0,125 e β = 0,25 → RTT"


def test_end_of_line_hyphenation_is_repaired_conservatively():
    text = (
        "Embora tal confi-\n"
        "guração funcione bem, o cabeçalho Accept-\n"
        "Language e a técnica de auto-\n"
        "aprendizagem continuam corretos. A auto-aprendizagem do comutador.\n"
    )
    chunks = chunk_pages([page(1, text)])
    body = chunks[0].text
    assert "configuração" in body
    assert "Accept-Language" in body
    # The hyphenated form appears elsewhere, so the legitimate hyphen stays.
    assert "auto-aprendizagem continuam" in body


def test_headings_set_chapter_section_and_subsection():
    pages = [
        page(30, "Capítulo 3 Camada de transporte 135\n"),
        page(
            40,
            "3.5 Transporte orientado para conexão: TCP\n\n"
            + PARA * 3
            + "\n\n3.5.5 Controle de fluxo\n\n"
            + PARA * 3,
            printed=16,
            source="verified",
        ),
    ]
    chunks = chunk_pages(pages)
    flow = [c for c in chunks if c.subsection == "3.5.5"]
    assert flow and flow[0].chapter == 3
    assert flow[0].chapter_title == "Camada de transporte"
    assert flow[0].section == "3.5"
    assert flow[0].subsection_title == "Controle de fluxo"
    assert flow[0].text.startswith("3.5.5 Controle de fluxo")
    assert flow[0].printed_start == 16 and flow[0].printed_source == "verified"


def test_table_of_contents_lines_are_not_headings():
    toc = "1.1 O que é a Internet? 2\n1.2 A periferia da Internet 9\n"
    chunks = chunk_pages([page(19, toc), page(20, PARA * 2)])
    assert all(c.section is None for c in chunks)


def test_out_of_order_numbers_do_not_reset_the_structure():
    text = (
        "4.3 O que há dentro de um roteador?\n\n"
        + PARA * 2
        + "\n\n2.1 Algo que parece título mas está fora de ordem\n\n"
        + PARA
    )
    chunks = chunk_pages([page(1, text)])
    assert {c.section for c in chunks} == {"4.3"}


def test_debris_lines_are_dropped_and_flagged_but_formulas_are_kept():
    text = (
        "A equação do atraso de transmissão é apresentada a seguir.\n"
        "Dime = is Re 0,0002\n"
        "[= O VW WO\n"
        "| ~ —\n"
        "FIGURA 4.1 A CAMADA DE REDE\n" + PARA
    )
    chunk = chunk_pages([page(1, text)])[0]
    assert "VW WO" not in chunk.text and "| ~" not in chunk.text
    assert chunk.unreadable_lines == 2
    # A garbled equation that looks like words cannot be told apart from text:
    # it is kept verbatim and the chunk is marked as containing a formula.
    assert "Dime = is Re 0,0002" in chunk.text
    assert {"unreadable", "figure", "formula"} <= chunk.flags
    assert "FIGURA 4.1 A CAMADA DE REDE" in chunk.text


def test_technical_lines_are_not_mistaken_for_debris():
    text = "TCP UDP HTTP DNS\nR2. Quais são as cinco áreas?\n802.11 e IPv6\n" + PARA
    chunk = chunk_pages([page(1, text)])[0]
    assert chunk.unreadable_lines == 0
    assert "TCP UDP HTTP DNS" in chunk.text and "802.11" in chunk.text


def test_tables_are_flagged():
    text = "TABELA 5.1 COMPARAÇÃO ENTRE DISPOSITIVOS\nHubs Roteadores Comutadores\n"
    assert "table" in chunk_pages([page(1, text + PARA)])[0].flags


def test_chunks_respect_size_limits_and_overlap():
    pages = [
        page(n, " ".join(f"Frase {n}-{i} sobre janela e fluxo." for i in range(40)))
        for n in range(1, 4)
    ]
    chunks = chunk_pages(pages, target=200, maximum=320, overlap=40)
    assert len(chunks) > 3
    assert all(c.tokens <= 320 for c in chunks)
    # Consecutive chunks overlap: the next one opens with the previous tail.
    for previous, current in zip(chunks, chunks[1:], strict=False):
        last = previous.text.rstrip().rsplit(". ", 1)[-1]
        first = current.text.split(". ", 1)[0]
        assert last in current.text
        assert first in previous.text


def test_long_paragraph_is_split_at_sentences_not_words():
    sentence = "A janela de congestionamento limita os dados em trânsito. "
    chunks = chunk_pages([page(1, sentence * 80)], target=150, maximum=250)
    assert len(chunks) > 1
    assert all(c.text.rstrip().endswith(".") for c in chunks)


def test_paragraph_continuing_on_next_page_keeps_both_pages():
    chunks = chunk_pages(
        [
            page(10, "O protocolo garante que os segmentos", 1, "verified"),
            page(11, "cheguem em ordem ao destinatário.", 2, "inferred"),
        ]
    )
    assert "segmentos cheguem em ordem" in chunks[0].text
    assert (chunks[0].page_start, chunks[0].page_end) == (10, 11)
    assert (chunks[0].printed_start, chunks[0].printed_end) == (1, 2)
    assert chunks[0].printed_source == "inferred"


def test_unknown_printed_page_is_not_reported():
    chunks = chunk_pages([page(1, PARA, 5, "verified"), page(2, PARA * 3)])
    spanning = [c for c in chunks if c.page_end == 2]
    assert spanning and all(c.printed_start is None for c in spanning)


def test_ocr_pages_are_flagged():
    assert "ocr" in chunk_pages([page(1, PARA)])[0].flags
    assert "ocr" not in chunk_pages([page(1, PARA, method="text")])[0].flags


def test_token_estimate_is_conservative():
    # 1 token per 3 characters overestimates typical Portuguese tokenization.
    assert estimate_tokens("a" * 300) == 100
    assert estimate_tokens("") == 0


def test_markdown_is_chunked_by_headings_with_front_matter_title():
    text = (
        "---\ntitle: ARP\nsummary: Resolve IP em MAC.\n---\n\n"
        "## Para que serve\n\nO ARP descobre o MAC de um vizinho IPv4.\n\n"
        "## Mensagens\n\nRequest em broadcast e reply em unicast.\n"
    )
    chunks = chunk_markdown(text)
    assert [c.section_title for c in chunks] == ["Para que serve", "Mensagens"]
    assert chunks[0].chapter_title == "ARP"
    assert chunks[0].page_start is None


def test_pages_dense_with_numbered_lines_are_treated_as_table_of_contents():
    toc = "\n".join(
        f"{c}.{s} Título da seção {c}.{s} o)" for c in (1, 2) for s in range(1, 5)
    )
    body = "1.1 O que é a Internet?\n\n" + PARA * 2
    chunks = chunk_pages([page(19, toc), page(26, body)])
    assert [c.section for c in chunks if c.page_start == 19] == [None]
    assert chunks[-1].section == "1.1"


def test_continuation_only_joins_consecutive_pages():
    chunks = chunk_pages(
        [page(10, "O protocolo garante que os segmentos"), page(12, "cheguem depois.")]
    )
    assert all("segmentos cheguem" not in c.text for c in chunks)


def test_back_matter_resets_the_section_context():
    chunks = chunk_pages(
        [
            page(500, "9.2 Arquitetura de gerenciamento\n\n" + PARA),
            page(
                641,
                "ÍNDICE + 51 Te\nGlobal System for Mobile Communications, padrões\n",
            ),
        ]
    )
    index = [c for c in chunks if c.page_start == 641][0]
    assert index.section is None and index.chapter is None
    assert index.chapter_title == "Índice"
