"""Deterministic recommendations of NetAtlas tools, articles, protocols and labs.

Only items from the generated catalog are returned, so every link exists.
Nothing is executed: a recommendation is a link the user may follow, and the
tool's own form, consent and server-side authorization still apply.
"""

from __future__ import annotations

from typing import Any

from netatlas.atlas.catalog import load_catalog
from netatlas.atlas.retrieval import normalize
from netatlas.atlas.synonyms import STOPWORDS

# Question cues → tool, with weights. Cues are accent-free word prefixes.
INTENTS: dict[str, tuple[tuple[str, int], ...]] = {
    "services": (
        ("dominio", 3), ("resolv", 3), ("dns", 3), ("porta", 2), ("servico", 2),
        ("http", 2), ("https", 2), ("tls", 1), ("tcp", 1), ("udp", 1),
    ),
    "routes": (
        ("caminho", 3), ("rota", 3), ("traceroute", 4), ("salto", 3), ("hop", 3),
    ),
    "ip-tools": (
        ("mascara", 4), ("sub-rede", 3), ("subrede", 3), ("cidr", 3), ("vlsm", 4),
        ("subnet", 3), ("broadcast", 1), ("endereco", 1),
    ),
    "latency": (
        ("latencia", 3), ("perda", 3), ("jitter", 3), ("ping", 2), ("atraso", 2),
    ),
    "diagnostics": (("conectividade", 3), ("alcanc", 2), ("respond", 1), ("icmp", 1)),
    "devices": (
        ("dispositivo", 3), ("vizinho", 3), ("inventario", 3), ("arp", 2), ("mac", 2),
        ("ndp", 2),
    ),
    "packets": (
        ("pcap", 4), ("captura", 3), ("wireshark", 3), ("cabecalho", 2),
        ("pacote", 1),
    ),
    "security": (("certificado", 4), ("tls", 2), ("seguranca", 2), ("auditoria", 2)),
    "monitoring": (("monitor", 3), ("disponibilidade", 3)),
    "alerts": (("alerta", 3),),
    "history": (("historico", 3),),
}  # fmt: skip
MAX_ITEMS = 3


def _words(text: str) -> list[str]:
    return [
        w.strip(".,;:!?()\"'")
        for w in normalize(text).replace("/", " ").split()
        if w.strip(".,;:!?()\"'") not in STOPWORDS
    ]


def _stem(word: str) -> str:
    return word[: max(5, len(word) - 2)] if len(word) >= 6 else word


def _matches(question: list[str], text: str) -> int:
    """How many question words appear (by stem) as word starts in `text`."""
    haystack = _words(text)
    count = 0
    for word in question:
        stem = _stem(word)
        if any(
            h in (word, word + "s") or (len(stem) >= 5 and h.startswith(stem))
            for h in haystack
        ):
            count += 1
    return count


def recommend(question: str) -> dict[str, list[dict[str, Any]]]:
    data = load_catalog()
    words = [w for w in _words(question) if len(w) > 1]
    tools = []
    for tool in data["tools"]:
        score = sum(
            weight
            for cue, weight in INTENTS.get(tool["id"], ())
            if any(w.startswith(cue) for w in words)
        )
        if score:
            tools.append((score, tool))
    tools.sort(key=lambda item: -item[0])

    def ranked(items: list[dict[str, Any]], fields: dict[str, int], minimum: int):
        scored = []
        for item in items:
            score = 0
            for name, weight in fields.items():
                value = item.get(name)
                text = " ".join(value) if isinstance(value, list) else value or ""
                score += weight * _matches(words, text)
            if score >= minimum:
                scored.append((score, item))
        scored.sort(key=lambda pair: -pair[0])
        # Keep only items close to the best one: a shared generic word
        # ("controle", "rede") must not pull unrelated pages in.
        best = scored[0][0] if scored else 0
        return [item for score, item in scored[:MAX_ITEMS] if score * 2 >= best]

    articles = ranked(data["articles"], {"title": 3, "keywords": 2, "summary": 1}, 4)
    protocols = ranked(data["protocols"], {"acronym": 5, "name": 2, "keywords": 1}, 5)
    labs = ranked(data["labs"], {"title": 3, "concepts": 2, "summary": 1}, 2)

    return {
        "tools": [
            {
                "id": t["id"],
                "title": t["title"],
                "route": t["route"],
                "summary": t["summary"],
                "guide": t["guide"],
            }
            for _, t in tools[:MAX_ITEMS]
        ],
        "articles": [
            {"title": a["title"], "route": a["route"], "summary": a["summary"]}
            for a in articles
        ],
        "protocols": [
            {"title": f"{p['acronym']} — {p['name']}", "route": p["route"]}
            for p in protocols
        ],
        "labs": [
            {"title": lab["title"], "route": lab["route"], "summary": lab["summary"]}
            for lab in labs
        ],
    }
