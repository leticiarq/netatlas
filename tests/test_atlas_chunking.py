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


def test_chapter_title_comes_from_the_running_header_of_the_body():
    body = PARA * 2
    pages = [
        page(247, "4.1 Introdução\n\n" + body),
        page(248, "A CAMADA DE REDE + 226\n\n" + body + "a Internet usa IP."),
        page(249, "228 * REDES DE COMPUTADORES E 4 INTERNET\n\n" + body),
        page(250, "A CAMADA DE REDE -» 228\n\n4.2 Redes de datagramas\n\n" + body),
        page(251, "5.1 Introdução à camada de enlace\n\n" + body),
        page(252, "CAMADA DE ENLACE: ENLACES E REDES LOCAIS + 3 p 4\n\n" + body),
        page(253, "REDES DE COMPUTADORES E A INTERNET * 230\n\n" + body),
        page(254, "6.1 Introdução\n\nREDES DE COMPUTADORES E 4 INTERNET 9\n" + body),
        page(255, "REDES DE COMPUTADORES E A INTERNET 231\n\n" + body),
    ]
    chunks = chunk_pages(pages)
    titles = {c.chapter: c.chapter_title for c in chunks}
    assert titles[4] == "A camada de rede"
    # Seen on one page only: not corroborated, so no title is invented.
    assert titles[5] is None
    # The book title repeats in every chapter and is never a chapter title.
    assert titles[6] is None


def test_body_title_wins_and_toc_only_fills_gaps():
    body = PARA * 2
    pages = [
        page(
            20, "Capítulo 3 Camada de transporte 135\nCapítulo 4 A camada de rede 225\n"
        ),
        page(30, "3.1 Introdução\n\n" + body),
        page(31, "CAMADA DE TRANSPORTE + 141\n\n" + body + " TCP e UDP."),
        page(32, "CAMADA DE TRANSPORTE + 143\n\n" + body),
        page(40, "4.1 Introdução\n\n" + body),
    ]
    titles = {c.chapter: c.chapter_title for c in chunk_pages(pages)}
    assert titles[3] == "Camada de transporte"
    assert titles[4] == "A camada de rede"


def test_heading_ending_with_a_year_is_not_a_toc_line():
    text = "1.7.4 A explosão da Internet: a década de 1990\n\n" + PARA * 2
    chunks = chunk_pages([page(71, text)])
    assert chunks[0].subsection == "1.7.4"
    assert chunks[0].subsection_title == "A explosão da Internet: a década de 1990"


def test_index_toc_and_bibliography_are_flagged_as_non_explanatory():
    chunks = chunk_pages(
        [
            page(30, "3.1 Introdução\n\n" + PARA),
            page(
                625, "REFERÊNCIAS\nRFC 793. POSTEL, J. Transmission Control Protocol.\n"
            ),
            page(641, "ÍNDICE + 51\nTCP, 165-210\nUDP, 145\n"),
        ]
    )
    flags = {c.page_start: c.flags for c in chunks}
    assert "navigation" not in flags[30] and "bibliography" not in flags[30]
    assert "bibliography" in flags[625]
    assert "navigation" in flags[641]


def test_chapter_opening_page_starts_the_new_chapter_before_its_first_section():
    body = PARA * 2
    pages = [
        page(570, "8.10 Resumo\n\n" + body),
        page(571, "SEGURANÇA EM REDES + 547\n\n" + body),
        page(572, "SEGURANÇA EM REDES + 549\n\n" + body),
        page(
            579,
            "GERENCIAMENTO\nDE REDE\nNeste capítulo, examinaremos a arquitetura.\n"
            + body,
        ),
        page(580, "9.1 O que é gerenciamento de rede?\n\n" + body),
        page(581, "GERENCIAMENTO DE REDE + 557\n\n" + body),
        page(583, "GERENCIAMENTO DE REDE + 559\n\n" + body),
    ]
    chunks = chunk_pages(pages)
    opening = [c for c in chunks if c.page_start == 579][0]
    assert opening.chapter == 9 and opening.chapter_title == "Gerenciamento de rede"
    assert opening.section is None
    assert [c for c in chunks if c.page_start == 570][0].section == "8.10"


def test_chapter_opening_tolerates_small_ocr_errors_but_not_other_titles():
    body = PARA * 2
    pages = [
        page(450, "6.9 Resumo\n\n" + body),
        page(451, "REDES SEM FIO + 427\n\n" + body),
        page(452, "REDES SEM FIO + 429\n\n" + body),
        page(457, "BEDES\nMULTIMÍDIA\nPessoas assistem vídeos pela Internet.\n" + body),
        page(458, "7.1 Aplicações\n\n" + body),
        page(459, "REDES MULTIMÍDIA + 435\n\n" + body),
        page(461, "REDES MULTIMÍDIA + 437\n\n" + body),
        page(470, "L\no\nSEGURANÇA EM REDES\nDE COMPUTADORE\nTexto inicial.\n" + body),
    ]
    chunks = chunk_pages(pages)
    assert [c for c in chunks if c.page_start == 457][0].chapter == 7
    # Not the expected chapter 8 title (unknown here): no chapter is invented.
    assert [c for c in chunks if "Texto inicial" in c.text][0].chapter == 7
    assert {c.chapter for c in chunks} == {6, 7}


def test_end_of_chapter_exercises_and_interviews_are_labeled_and_flagged():
    body = PARA * 2
    pages = [
        page(73, "1.8 RESUMO\n\n" + body),
        page(
            74,
            "EXERCÍCIOS\nR1. Qual a diferença entre hospedeiro e sistema final?\n",
        ),
        page(
            76,
            "PROBLEMAS\nP1. Projete e descreva um protocolo de nível de aplicação.\n",
        ),
        page(
            84, "ENTREVISTA\nLeonard Kleinrock é professor de ciência da computação.\n"
        ),
        page(86, "2.1 PRINCÍPIOS DE APLICAÇÕES DE REDE\n\n" + body),
    ]
    chunks = chunk_pages(pages)
    by_page = {c.page_start: c for c in chunks}
    assert by_page[74].section is None and by_page[74].chapter == 1
    assert by_page[74].section_title == "Exercícios" and "exercise" in by_page[74].flags
    assert by_page[76].section_title == "Problemas" and "exercise" in by_page[76].flags
    assert "interview" in by_page[84].flags
    assert "exercise" not in by_page[86].flags and by_page[86].section == "2.1"


def test_upper_case_section_titles_use_the_body_casing():
    text = (
        "3.5 TRANSPORTE ORIENTADO PARA CONEXÃO: TCP\n\n"
        + PARA * 2
        + "O TCP da Internet é orientado para conexão.\n"
    )
    chunks = chunk_pages([page(193, text)])
    assert chunks[0].section_title == "Transporte orientado para conexão: TCP"
    text = "4.4 O PROTOCOLO DA INTERNET (IP): REPASSE\n\nA Internet usa o IP.\n" * 3
    chunks = chunk_pages([page(269, text)])
    assert chunks[0].section_title == "O protocolo da Internet (IP): repasse"


def test_upper_case_heading_continued_on_the_next_line_is_joined():
    text = (
        "5.5 VIRTUALIZAÇÃO DE ENLACE: UMA REDE COMO CAMADA DE\n"
        "ENLACE\n"
        "Esta seção sintética fala de enlaces simulados em testes, e então\n"
        + PARA * 2
        + "Voice-over-IP usa a Internet.\n"
    )
    chunks = chunk_pages([page(383, text)])
    assert chunks[0].section_title == (
        "Virtualização de enlace: uma rede como camada de enlace"
    )
    assert not chunks[0].text.startswith(
        "5.5 VIRTUALIZAÇÃO DE ENLACE: UMA REDE COMO CAMADA DE ENLACE ENLACE"
    )
    title = chunk_pages(
        [page(476, "7.3 VOICE-OVER-IP\n\n" + PARA + "O Voice-over-IP é usado.\n")]
    )
    assert title[0].section_title == "Voice-over-IP"
    asn = chunk_pages([page(596, "9.4 ASN.1\n\n" + PARA)])
    assert asn[0].section_title == "ASN.1"
