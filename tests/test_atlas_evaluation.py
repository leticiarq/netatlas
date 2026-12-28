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


def chunk(section, subsection=None, page=10, printed=None, source=None, title="T"):
    return {
        "section": section, "subsection": subsection, "section_title": title,
        "subsection_title": title if subsection else None, "page_start": page,
        "printed_start": printed, "printed_source": source,
    }  # fmt: skip


def test_structure_uses_body_headings_and_reports_gaps():
    chunks = [
        chunk("1.7", "1.7.3", 60, 36, "verified"),
        chunk("1.7", "1.7.3", 61, 37, "verified"),
        chunk("1.7", "1.7.5", 62, 38, "inferred"),
        chunk("1.8", None, 63, None, None),
    ]
    report = evaluation.structure_report(FakeKB({}, chunks), "d")
    numbers = [s["number"] for s in report["sections"]]
    assert numbers == ["1.7.3", "1.7.5", "1.8"]
    first = report["sections"][0]
    assert first["pdf_page"] == 60 and first["printed_page"] == 36
    assert first["printed_source"] == "verified"
    unknown = report["sections"][2]
    assert unknown["printed_page"] is None and unknown["printed_source"] is None
    assert report["gaps"] == [{"after": "1.7.3", "missing": "1.7.4", "next": "1.7.5"}]


def test_structure_compares_body_with_toc_without_inventing_pages():
    toc = "\n".join(
        ["SUMÁRIO"]
        + [f"3.5.{n} Título {n} {180 + n}" for n in range(1, 6)]
        + ["3.5.6 Gerenciamento 13", "3.6 Princípios 194"]
    )
    chunks = [
        chunk("3.5", "3.5.5", 210, 185, "verified"),
        chunk("3.5", "3.5.6", 214, 188, "inferred"),
        chunk("3.6", None, 220, None, None),
        chunk("3.8", None, 240, 250, "verified"),
    ]
    report = evaluation.structure_report(FakeKB({19: toc}, chunks), "d")
    assert {"3.5.1", "3.5.2"} <= set(report["toc_only"])
    assert report["body_only"] == ["3.8"]
    assert report["page_mismatch"] == [
        {"number": "3.5.6", "body": 188, "toc": 13, "printed_source": "inferred"}
    ]
    # Unknown body page is never compared or filled from the TOC.
    assert all(m["number"] != "3.6" for m in report["page_mismatch"])
    assert report["sections"][2]["printed_page"] is None
    assert report["sections"][2]["toc_page"] == 194
    assert report["toc_out_of_order"] == ["3.5.6"]


def test_missing_first_subsection_is_reported_when_its_parent_exists():
    chunks = [chunk("7.4", None, 480), chunk("7.4", "7.4.2", 488)]
    report = evaluation.structure_report(FakeKB({}, chunks), "d")
    assert report["gaps"] == [{"after": "7.4", "missing": "7.4.1", "next": "7.4.2"}]
