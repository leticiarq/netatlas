import sqlite3

import pytest

from netatlas.atlas import catalog, store
from netatlas.atlas.documents import KnowledgeBase, TextSource
from netatlas.atlas.retrieval import SearchFilters, search


def source(key="netatlas:learning/x", text="## Para que serve\n\nO ARP resolve MAC."):
    return TextSource(
        key=key,
        title="ARP e NDP",
        category="netatlas-artigo",
        priority=60,
        route="#learning/data-link/arp-e-ndp",
        text=text,
    )


@pytest.fixture
def kb(tmp_path):
    return KnowledgeBase(tmp_path / "kb")


def test_catalog_lists_existing_routes_and_tools():
    data = catalog.load_catalog()
    assert {t["id"] for t in data["tools"]} >= {"diagnostics", "ip-tools", "routes"}
    assert all(item["route"].startswith("#") for item in data["articles"])
    assert catalog.known_routes() >= {"#ip-tools", "#protocols/arp", "#glossary/ack"}


def test_builtin_sources_read_the_project_markdown():
    sources = catalog.builtin_sources()
    routes = {s.route for s in sources}
    assert "#protocols/arp" in routes
    assert any(r.startswith("#learning/") for r in routes)
    assert any(s.category == "netatlas-glossario" for s in sources)
    assert all(s.text.strip() or s.sections for s in sources)


def test_sync_indexes_text_sources_with_routes(kb):
    result = kb.sync_text_sources([source()])
    assert result == {"added": 1, "updated": 0, "removed": 0, "unchanged": 0}
    hits = search(kb, "ARP")
    assert hits[0].route == "#learning/data-link/arp-e-ndp"
    assert hits[0].kind == "markdown"


def test_sync_is_idempotent_and_updates_changed_content(kb):
    kb.sync_text_sources([source()])
    assert kb.sync_text_sources([source()])["unchanged"] == 1
    changed = source(text="## Para que serve\n\nO ARP usa broadcast no enlace.")
    assert kb.sync_text_sources([changed])["updated"] == 1
    assert search(kb, "broadcast")
    assert not search(kb, "resolve MAC", filters=SearchFilters(category="x"))


def test_sync_removes_builtin_sources_that_no_longer_exist(kb):
    kb.sync_text_sources([source(), source(key="netatlas:learning/y")])
    result = kb.sync_text_sources([source()])
    assert result["removed"] == 1
    origins = [d for d in kb.list_documents() if d["status"] != "removed"]
    assert len(origins) == 1


def test_sync_preserves_the_users_enable_choice(kb):
    kb.sync_text_sources([source()])
    doc = kb.list_documents()[0]
    kb.set_enabled(doc["id"], False)
    kb.sync_text_sources([source(text="## Novo\n\nTexto novo sobre ARP.")])
    assert kb.get(doc["id"])["enabled"] is False


def test_sections_get_their_own_routes(kb):
    glossary = TextSource(
        key="netatlas:glossary",
        title="Glossário NetAtlas",
        category="netatlas-glossario",
        priority=55,
        route="#glossary",
        text="",
        sections=(
            ("#glossary/ack", "ACK (acknowledgment)", "Confirmação de recebimento."),
            ("#glossary/rtt", "RTT (round-trip time)", "Tempo de ida e volta."),
        ),
    )
    kb.sync_text_sources([glossary])
    assert search(kb, "ida e volta")[0].route == "#glossary/rtt"


def test_imported_books_are_never_touched_by_sync(kb, tmp_path):
    kb.sync_text_sources([source()])
    assert all(d["origin"] == "netatlas" for d in kb.list_documents())


def test_existing_database_without_route_columns_is_migrated(tmp_path):
    directory = tmp_path / "kb"
    directory.mkdir(mode=0o700)
    database = directory / "knowledge.sqlite3"
    store.private_file(database)
    legacy = sqlite3.connect(database)
    legacy.executescript(
        store.SCHEMA.replace("    route TEXT,\n", "").replace(
            "    origin TEXT NOT NULL DEFAULT 'import',\n", ""
        )
    )
    legacy.close()
    KnowledgeBase(directory)
    with sqlite3.connect(database) as db:
        columns = {row[1] for row in db.execute("PRAGMA table_info(documents)")}
        chunk_columns = {row[1] for row in db.execute("PRAGMA table_info(chunks)")}
    assert {"route", "origin"} <= columns and "route" in chunk_columns
