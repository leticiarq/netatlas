import pytest

from netatlas.atlas import catalog
from netatlas.atlas.tools import recommend


def tool_ids(question):
    return [t["id"] for t in recommend(question)["tools"]]


@pytest.mark.parametrize(
    ("question", "tool"),
    [
        ("Como saber se um domínio está resolvendo?", "services"),
        ("Como entender o caminho de um pacote?", "routes"),
        ("Como calcular uma máscara de sub-rede?", "ip-tools"),
        ("Por que a latência e a perda estão altas?", "latency"),
        ("Quais dispositivos estão na minha rede local?", "devices"),
        ("Como analisar um arquivo PCAP?", "packets"),
        ("O certificado TLS do servidor está válido?", "security"),
    ],
)
def test_recommends_existing_tools_for_typical_questions(question, tool):
    ids = tool_ids(question)
    assert ids and ids[0] == tool


def test_every_recommendation_points_to_an_existing_route():
    routes = catalog.known_routes()
    result = recommend("Como funciona o ARP e como ver a tabela de vizinhos?")
    for group in ("tools", "articles", "protocols", "labs"):
        for item in result[group]:
            assert item["route"] in routes


def test_tool_recommendation_carries_purpose_and_guide():
    tool = recommend("Como entender o caminho de um pacote?")["tools"][0]
    assert tool["title"] == "Rotas"
    assert tool["guide"] == "#help/tools/routes"
    assert tool["summary"]


def test_learning_content_and_labs_are_related_to_the_question():
    result = recommend("O que é encapsulamento?")
    assert any("encapsulamento" in a["title"].lower() for a in result["articles"])
    assert any(lab["route"].startswith("#labs/") for lab in result["labs"])


def test_unrelated_question_recommends_nothing():
    assert recommend("Qual a receita de bolo de cenoura?") == {
        "tools": [],
        "articles": [],
        "protocols": [],
        "labs": [],
    }


def test_recommendations_are_bounded():
    result = recommend("TCP UDP DNS HTTP TLS ARP ICMP IP Ethernet roteamento")
    assert all(len(items) <= 3 for items in result.values())


def test_generic_words_do_not_pull_unrelated_articles():
    titles = [
        a["title"]
        for a in recommend(
            "Qual a diferença entre controle de fluxo e congestionamento?"
        )["articles"]
    ]
    assert titles == ["Controle de fluxo e controle de congestionamento"]


def test_plural_acronyms_match_and_concept_labs_are_found():
    assert recommend("O que é uma VLAN?")["articles"]
    assert recommend("Como funciona o algoritmo de Dijkstra?")["labs"]
