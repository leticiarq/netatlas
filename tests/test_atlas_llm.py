"""Ollama client with a fake transport (no network, no model)."""

from __future__ import annotations

import io
import json
import urllib.error
from threading import Event

import pytest

from netatlas.atlas.llm import (
    Cancelled,
    ModelUnavailable,
    OllamaClient,
    Usage,
    local_model,
    local_url,
)


class FakeResponse(io.BytesIO):
    def __iter__(self):
        return iter(self.getvalue().splitlines(keepends=True))


def stream(*parts: str, final: dict | None = None) -> bytes:
    lines = [json.dumps({"message": {"content": p}, "done": False}) for p in parts]
    done = {
        "message": {"content": ""},
        "done": True,
        "done_reason": "stop",
        "load_duration": 2_000_000_000,
        "prompt_eval_count": 120,
        "eval_count": len(parts),
        "eval_duration": 1_000_000_000,
    }
    lines.append(json.dumps(final or done))
    return "\n".join(lines).encode()


class Recorder:
    def __init__(self, responses: dict[str, object]) -> None:
        self.responses, self.requests = responses, []

    def __call__(self, request, timeout):
        self.requests.append(request)
        path = request.full_url.split("11434", 1)[1]
        answer = self.responses.get(path)
        if isinstance(answer, BaseException):
            raise answer
        if answer is None:
            raise urllib.error.URLError(ConnectionRefusedError())
        body = answer if isinstance(answer, bytes) else json.dumps(answer).encode()
        return FakeResponse(body)


TAGS = {
    "models": [
        {
            "name": "qwen3-vl:2b-instruct",
            "size": 1930568531,
            "details": {"parameter_size": "1.7B", "quantization_level": "Q4_K_M"},
        }
    ]
}


@pytest.mark.parametrize(
    "url",
    [
        "http://10.0.0.5:11434",
        "https://127.0.0.1:11434",
        "http://ollama.example.com",
        "http://127.0.0.1:11434/api",
        "http://user:pw@127.0.0.1:11434",
        "http://0.0.0.0:11434",
    ],
)
def test_only_loopback_http_urls_are_accepted(url):
    with pytest.raises(ValueError, match="somente local"):
        local_url(url)


def test_loopback_urls_are_normalized():
    assert local_url("http://127.0.0.1:11434/") == "http://127.0.0.1:11434"
    assert local_url("http://[::1]:11434") == "http://[::1]:11434"
    assert local_url("http://localhost:11434") == "http://localhost:11434"


@pytest.mark.parametrize("name", ["gpt-oss:120b-cloud", "x:cloud", "", "a b", "m;rm"])
def test_cloud_and_malformed_model_names_are_refused(name):
    with pytest.raises(ValueError):
        local_model(name)


def test_status_reports_an_installed_local_model():
    fake = Recorder({"/api/version": {"version": "0.40.14"}, "/api/tags": TAGS,
                     "/api/ps": {"models": []}})  # fmt: skip
    status = OllamaClient(opener=fake).status()
    assert status["available"] is True
    assert status["parameters"] == "1.7B"
    assert status["loaded"] is False
    assert all(r.get_method() == "GET" for r in fake.requests)


def test_status_never_raises_when_ollama_is_down():
    status = OllamaClient(opener=Recorder({})).status()
    assert status == {
        "available": False,
        "reason": "Ollama local não está respondendo",
        "model": "qwen3-vl:2b-instruct",
    }


def test_missing_model_is_reported_and_never_downloaded():
    fake = Recorder({"/api/version": {"version": "1"}, "/api/tags": {"models": []},
                     "/api/ps": {"models": []}})  # fmt: skip
    status = OllamaClient(opener=fake).status()
    assert status["available"] is False
    assert "não baixa" in status["reason"]
    assert not any("pull" in r.full_url for r in fake.requests)


def test_remote_entries_in_the_local_list_are_refused():
    tags = {"models": [{**TAGS["models"][0], "remote_host": "https://ollama.com"}]}
    fake = Recorder({"/api/version": {"version": "1"}, "/api/tags": tags,
                     "/api/ps": {"models": []}})  # fmt: skip
    assert OllamaClient(opener=fake).status()["available"] is False


def test_chat_streams_text_and_records_usage():
    fake = Recorder({"/api/chat": stream("Olá", ", ", "mundo")})
    usage = Usage()
    client = OllamaClient(opener=fake, num_ctx=4096, max_tokens=300)
    text = "".join(client.chat([{"role": "user", "content": "oi"}], usage=usage))
    assert text == "Olá, mundo"
    body = json.loads(fake.requests[0].data)
    assert body["options"]["num_ctx"] == 4096
    assert body["options"]["num_predict"] == 300
    assert body["keep_alive"] == "2m"
    assert body["options"]["num_thread"] == 6
    assert body["options"]["repeat_penalty"] > 1
    assert usage.prompt_tokens == 120
    assert usage.tokens_per_second == 3
    assert usage.load_seconds == 2
    assert usage.first_token_seconds is not None


def test_cancel_stops_between_tokens():
    fake = Recorder({"/api/chat": stream("a", "b", "c")})
    cancel = Event()
    chunks = OllamaClient(opener=fake).chat([], cancel=cancel)
    assert next(chunks) == "a"
    cancel.set()
    with pytest.raises(Cancelled):
        next(chunks)


def test_connection_refused_is_model_unavailable():
    with pytest.raises(ModelUnavailable):
        list(OllamaClient(opener=Recorder({})).chat([]))


def test_missing_model_on_chat_is_reported():
    error = urllib.error.HTTPError("u", 404, "nf", {}, None)
    with pytest.raises(ModelUnavailable, match="não instalado"):
        list(OllamaClient(opener=Recorder({"/api/chat": error})).chat([]))


def test_structured_output_schema_is_forwarded():
    fake = Recorder({"/api/chat": stream('{"termos": []}')})
    schema = {"type": "object"}
    OllamaClient(opener=fake).complete([], schema=schema, max_tokens=80)
    body = json.loads(fake.requests[0].data)
    assert body["format"] == schema
    assert body["options"]["num_predict"] == 80


def test_unload_asks_ollama_to_free_memory():
    fake = Recorder({"/api/generate": {"done": True}})
    OllamaClient(opener=fake).unload()
    assert json.loads(fake.requests[0].data)["keep_alive"] == 0


def test_proxy_variables_are_ignored(monkeypatch):
    from netatlas.atlas import llm

    monkeypatch.setenv("http_proxy", "http://proxy.example:3128")
    handlers = []

    class Stop(Exception):
        pass

    class Opener:
        def open(self, request, timeout):
            raise Stop

    def spy(*args):
        handlers.extend(args)
        return Opener()

    monkeypatch.setattr(llm.urllib.request, "build_opener", spy)
    with pytest.raises(Stop):
        llm._open(llm.urllib.request.Request("http://127.0.0.1:11434/"), 0.5)
    assert any(getattr(h, "proxies", None) == {} for h in handlers)


def test_stream_that_ends_without_done_is_not_a_complete_answer():
    body = json.dumps({"message": {"content": "metade"}, "done": False}).encode()
    fake = Recorder({"/api/chat": body})
    with pytest.raises(ModelUnavailable, match="interrompida"):
        list(OllamaClient(opener=fake).chat([{"role": "user", "content": "oi"}]))
