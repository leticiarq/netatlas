"""NetAtlas content known to the assistant: routes, tools and built-in sources.

`catalog.json` is generated from the educational area by
`npm --prefix src/netatlas/web run atlas:catalog` and checked by a frontend
test, so every link the assistant returns points to a page that exists.
Article bodies are read from the same Markdown files the frontend renders.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from netatlas.atlas.documents import TextSource, text_source_id

CATALOG_PATH = Path(__file__).with_name("catalog.json")
CONTENT_DIR = Path(__file__).parent.parent / "web" / "src" / "knowledge" / "content"
ROUTED = ("tools", "articles", "protocols", "help", "labs", "experiments", "glossary")


@lru_cache(maxsize=1)
def load_catalog() -> dict[str, Any]:
    data = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    if data.get("version") != 1:
        raise ValueError("versão do catálogo do Atlas não suportada")
    return data


def known_routes() -> set[str]:
    data = load_catalog()
    routes = {item["route"] for key in ROUTED for item in data[key]}
    routes |= {t["guide"] for t in data["tools"] if t["guide"]}
    return routes


def study_page(route: str) -> dict[str, str] | None:
    """The article or protocol page at `route`, or None if there is none."""
    data = load_catalog()
    for key in ("articles", "protocols"):
        for item in data[key]:
            if item["route"] == route:
                title = item.get("title") or f"{item['acronym']} — {item['name']}"
                return {
                    "title": title,
                    "route": route,
                    "document_id": text_source_id(f"netatlas:{key}/{item['id']}"),
                }
    return None


def read_content(relative: str) -> str | None:
    path = (CONTENT_DIR / relative).resolve()
    if CONTENT_DIR.resolve() not in path.parents or not path.is_file():
        return None  # Markdown not shipped (e.g. a wheel built without it)
    return path.read_text(encoding="utf-8")


def builtin_sources() -> list[TextSource]:
    """Articles, protocols, help pages and the glossary as indexable sources."""
    data = load_catalog()
    sources: list[TextSource] = []
    groups = (
        ("articles", "netatlas-artigo", 60, lambda a: a["title"]),
        (
            "protocols",
            "netatlas-protocolo",
            60,
            lambda p: f"{p['acronym']} — {p['name']}",
        ),
        ("help", "netatlas-ajuda", 50, lambda h: h["title"]),
    )
    for key, category, priority, title in groups:
        for item in data[key]:
            text = read_content(item["file"])
            if text is None:
                continue
            sources.append(
                TextSource(
                    key=f"netatlas:{key}/{item['id']}",
                    title=title(item),
                    category=category,
                    priority=priority,
                    route=item["route"],
                    text=text,
                )
            )
    sources.append(
        TextSource(
            key="netatlas:glossary",
            title="Glossário NetAtlas",
            category="netatlas-glossario",
            priority=55,
            route="#glossary",
            text="",
            sections=tuple(
                (
                    g["route"],
                    f"{g['term']} ({g['en']})" if g["en"] else g["term"],
                    g["definition"],
                )
                for g in data["glossary"]
            ),
        )
    )
    return sources
