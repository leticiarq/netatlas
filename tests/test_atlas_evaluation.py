from types import SimpleNamespace

from netatlas.atlas import evaluation
from netatlas.atlas.evaluation import section_range, table_of_contents

TOC = "\n".join(
    [
        "SUMÁRIO",
        "3.5 Transporte orientado para conexão: TCP 165",
        "3.5.4 Transferência confiável de dados 177",
        "3.5.5 Controle de fluxo 186",
        "3.5.6 Gerenciamento da conexão TCP 188",
        "3.6 Princípios de controle de congestionamento 194",
        "3.7 Controle de congestionamento no TCP 201",
    ]
)


class FakeKB:
    def __init__(self, pages, chunks=()):
        self._pages, self._chunks = pages, list(chunks)

    def pages(self, doc_id):
        return [{"page": n, "status": "ok"} for n in self._pages]

    def page_text(self, doc_id, page):
        return self._pages[page]

    def chunks(self, doc_id):
        return self._chunks


def test_table_of_contents_is_read_only_from_dense_toc_pages():
    kb = FakeKB({19: TOC, 200: "3.5.5 Controle de fluxo 186\nTexto corrido."})
    toc = table_of_contents(kb, "d")
    assert toc["3.5.5"] == 186 and toc["3.7"] == 201
    assert len(toc) == 6


def test_section_range_ends_at_the_next_section():
    toc = table_of_contents(FakeKB({19: TOC}), "d")
    assert section_range(toc, "3.5.5") == (186, 188)
    assert section_range(toc, "3.5") == (165, 177)
    assert section_range(toc, "9.9") is None


def test_evaluate_reports_metadata_only(monkeypatch):
    kb = FakeKB({19: TOC}, [{"section": "3.5", "subsection": "3.5.5"}])
    hit = SimpleNamespace(
        document_id="d", subsection="3.5.5", section="3.5", page_start=210,
        page_end=210, printed_start=186, printed_end=186, printed_source="verified",
        flags=["ocr"], tokens=300, category="livro", text="TEXTO PRIVADO DO LIVRO",
    )  # fmt: skip
    monkeypatch.setattr(evaluation, "search", lambda *a, **k: [hit])
    report = evaluation.evaluate(kb, "d")
    flow = next(q for q in report["questions"] if "fluxo" in q["question"])
    assert flow["first_relevant_rank"] == 1 and flow["page_checks"] == "1/1"
    assert "TEXTO PRIVADO" not in str(report)
    assert report["toc_sections_found_in_body"] == 1
