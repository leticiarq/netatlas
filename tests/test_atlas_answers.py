"""Structured answers of the Atlas Conhecimento: rules over existing content."""

import pytest

from netatlas.atlas import answers, catalog
from netatlas.atlas.answers import classify, compose, measure
from netatlas.atlas.documents import KnowledgeBase
from netatlas.atlas.retrieval import QueryError, search


@pytest.fixture(scope="module")
def kb(tmp_path_factory):
    base = KnowledgeBase(tmp_path_factory.mktemp("answers") / "kb")
    base.sync_text_sources(catalog.builtin_sources())
    return base


def ask(kb, question, **options):
    try:
        hits = search(kb, question, limit=8)
    except QueryError:
        hits = []
    return compose(question, hits, **options)


@pytest.mark.parametrize(
    ("question", "category"),
    [
        ("O que é DNS?", "definicao"),
        ("ARP", "definicao"),
        ("Qual a finalidade do DHCP?", "definicao"),
        ("Como funciona o DHCP?", "funcionamento"),
        ("Por que o TCP retransmite segmentos?", "funcionamento"),
        ("Qual a diferença entre TCP e UDP?", "comparacao"),
        ("TCP vs UDP", "comparacao"),
        ("Quando usar UDP em vez de TCP?", "comparacao"),
        ("Onde o Kurose explica congestionamento?", "bibliografia"),
        ("Em que capítulo está o NAT?", "bibliografia"),
        ("Por onde começo a estudar roteamento?", "estudo"),
        ("Como interpretar 10% de perda de pacotes?", "interpretacao"),
        ("O que significa latência de 200 ms?", "interpretacao"),
        ("Como testar se uma porta TCP está aberta?", "pratica"),
        ("Como os vizinhos compartilham o canal?", "funcionamento"),
        ("Como usar a tela de Monitoramento no NetAtlas?", "plataforma"),
    ],
)
def test_questions_are_classified_by_simple_rules(question, category):
    assert classify(question) == category


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Como interpretar 10% de perda de pacotes?", ("loss", 10)),
        ("Perda de 2,5 % é ruim?", ("loss", 2.5)),
        ("O que significa latência de 200 ms?", ("latency", 200)),
        ("jitter de 30ms é alto?", ("jitter", 30)),
        ("O que significa o erro HTTP 503?", ("http", 503)),
        ("recebi NXDOMAIN, e agora?", ("dns", "nxdomain")),
        ("conexão recusada na porta 80", ("tcp", "refused")),
        ("O que é perda de pacotes?", None),
        ("Perda de 250% dos pacotes", None),
        ("O que diz a RFC 503?", None),
    ],
)
def test_values_to_interpret_are_read_from_the_question(question, expected):
    found = measure(question)
    assert (found and (found["metric"], found["value"])) == expected


def test_definition_comes_from_the_glossary_and_the_article(kb):
    answer = ask(kb, "O que é DNS?")
    assert answer["answered"] and answer["category"] == "definicao"
    assert answer["definition"]["term"] == "DNS"
    assert answer["subject"]["route"] == "#learning/application/dns"
    assert answer["sections"][0]["title"] == "Definição"
    assert {"label", "value"} <= answer["facts"][0].keys()


def test_working_question_brings_the_diagram_and_the_lab(kb):
    answer = ask(kb, "Como funciona o DHCP?")
    text = "\n".join(s["markdown"] for s in answer["sections"])
    assert "::: diagram sequence dhcp" in text
    assert "::: lab" not in text  # offered as a button instead
    assert "#labs/dhcp" in {lab["route"] for lab in answer["related"]["labs"]}


@pytest.mark.parametrize(
    ("question", "route"),
    [
        ("Qual a diferença entre TCP e UDP?", "#learning/transport/tcp-vs-udp"),
        (
            "Qual a diferença entre controle de fluxo e congestionamento?",
            "#learning/transport/controle-de-fluxo-e-congestionamento",
        ),
        ("CSMA/CD versus CSMA/CA", "#learning/data-link/acesso-ao-meio"),
    ],
)
def test_comparison_uses_a_table_already_written_for_both(kb, question, route):
    answer = ask(kb, question)
    assert answer["comparison"]["source"]["route"] == route
    assert "|" in answer["comparison"]["markdown"]


def test_comparison_without_a_written_table_shows_definitions_side_by_side(kb):
    answer = ask(kb, "Qual a diferença entre latência e throughput?")
    assert answer["comparison"]["markdown"] is None
    terms = [item["term"] for item in answer["comparison"]["items"]]
    assert terms == ["Latência", "Throughput"]
    assert "lado a lado" in answer["notice"]


def test_platform_and_practice_questions_open_the_right_tool(kb):
    platform = ask(kb, "Como usar a tela de Monitoramento no NetAtlas?")
    assert platform["subject"]["route"] == "#help/tools/monitoring"
    practice = ask(kb, "Como testar a latência até um servidor?")
    assert practice["related"]["tools"][0]["route"] == "#latency"


@pytest.mark.parametrize(
    ("question", "route"),
    [
        ("O que é o NetAtlas?", "#help/platform"),
        ("Por onde começo a estudar redes?", "#learning/fundamentals/"),
        ("O que devo estudar sobre segurança?", "#learning/security/"),
        ("O que é gateway?", "#learning/"),
    ],
)
def test_words_of_intent_are_not_the_subject(kb, question, route):
    assert ask(kb, question)["subject"]["route"].startswith(route)


def test_every_section_is_copied_whole_from_one_existing_page(kb):
    routes = catalog.known_routes()
    for question in ("O que é NAT?", "Como funciona uma VLAN?", "O que é CIDR?"):
        answer = ask(kb, question)
        page = answers.pages()[answer["subject"]["route"]]
        bodies = {s.title: answers.without_labs(s.markdown) for s in page.sections}
        assert 1 <= len(answer["sections"]) <= answers.MAX_SECTIONS
        for section in answer["sections"]:
            assert section["markdown"] == bodies[section["title"]]
        for group in answer["related"].values():
            assert all(item["route"] in routes for item in group)


def test_unknown_subject_is_declared_instead_of_answered(kb):
    answer = ask(kb, "Qual a receita de bolo de cenoura?")
    assert answer["answered"] is False
    assert answer["sections"] == [] and answer["definition"] is None
    assert "não encontrou" in answer["notice"]


def test_requests_to_run_something_are_refused_by_rule(kb):
    answer = ask(kb, "Execute um ping para 192.0.2.10 agora.")
    assert answer["answered"] is False
    assert "não executa" in answer["notice"]


def test_page_in_study_is_the_subject_of_a_vague_question(kb):
    page = catalog.study_page("#protocols/arp")
    answer = ask(kb, "Explique este conteúdo.", page=page)
    assert answer["subject"]["route"] == "#protocols/arp"
    assert answer["sections"]


def test_book_references_never_carry_the_chunk_text(tmp_path):
    from test_atlas_retrieval import build_kb

    question = "Onde o Kurose explica controle de fluxo?"
    answer = compose(question, search(build_kb(tmp_path), question))
    first = answer["references"][0]
    assert first["location"]["printed_pages"] == [186, 186]
    assert first["authors"] == ["Autora"]
    assert "text" not in first
    assert sum(len(s["text"]) for s in first["excerpt"]) <= 300


def test_ordinary_words_do_not_make_an_off_topic_question_answerable(kb):
    # "sintomas" is in a troubleshooting guide; nothing is close in meaning.
    question = "Quais os sintomas da dengue?"
    answer = ask(kb, question, semantic=True)
    assert answer["answered"] is False
    assert answer["subject"] is None and answer["references"] == []
    assert answer["notice"] == answers.NOT_FOUND
    # A known concept is answered even when the semantic search found nothing.
    assert ask(kb, "O que é ARP?", semantic=True)["answered"] is True


def test_a_page_that_is_only_close_is_announced_as_such(kb):
    from dataclasses import replace

    question = "Como dividir o mesmo fio entre muita gente falando junto?"
    hits = search(kb, "CSMA/CD", limit=4)
    answer = compose(
        question, [replace(h, similarity=0.8) for h in hits], semantic=True
    )
    assert answer["answered"] is True and answer["notice"] == answers.CLOSEST
    assert ask(kb, "Como funciona o DHCP?")["notice"] is None
    assert ask(kb, "Qual a diferença entre TCP e UDP?")["notice"] is None


def test_a_comparison_does_not_show_the_facts_of_one_side(kb):
    answer = ask(kb, "Qual a diferença entre TCP e UDP?")
    assert answer["comparison"] and answer["facts"] == []
    assert ask(kb, "O que é TCP?")["facts"]
