"""Client for a local Ollama server: loopback only, no cloud models, no fallback.

The model runs in Ollama's own process, never inside the API. Every request is
bounded (context, answer length, timeout) and can be cancelled between tokens;
closing the HTTP stream makes Ollama stop generating.
"""

from __future__ import annotations

import ipaddress
import json
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from threading import Event
from typing import Any, ClassVar, Protocol
from urllib.parse import urlsplit

DEFAULT_URL = "http://127.0.0.1:11434"
DEFAULT_MODEL = "qwen3-vl:2b-instruct"


class ModelUnavailable(Exception):
    """Ollama is not running, not local, or the model is missing; safe to show."""


class Cancelled(Exception):
    """The user cancelled the generation."""


def local_url(url: str) -> str:
    """Accept only http://<loopback>:<port>; anything else could leave the machine."""
    parts = urlsplit(url)
    host = parts.hostname or ""
    try:
        loopback = host == "localhost" or ipaddress.ip_address(host).is_loopback
    except ValueError:
        loopback = False
    if (
        parts.scheme != "http"
        or not loopback
        or parts.username
        or parts.password
        or parts.path not in {"", "/"}
        or parts.query
        or parts.fragment
    ):
        raise ValueError("o Ollama deve estar em http://127.0.0.1 (somente local)")
    return f"http://{parts.netloc}"


def local_model(name: str) -> str:
    """Refuse names of Ollama cloud models (served remotely)."""
    if (
        not name
        or len(name) > 100
        or "cloud" in name.lower()
        or not all(c.isalnum() or c in ":._-/" for c in name)
    ):
        raise ValueError("modelo inválido ou remoto")
    return name


@dataclass
class Usage:
    """Measurements reported by Ollama plus wall-clock times seen by the client."""

    load_seconds: float = 0.0
    prompt_tokens: int = 0
    answer_tokens: int = 0
    first_token_seconds: float | None = None
    total_seconds: float = 0.0
    tokens_per_second: float | None = None
    stop_reason: str | None = None

    def public(self) -> dict[str, Any]:
        return {
            k: (round(v, 2) if isinstance(v, float) else v)
            for k, v in vars(self).items()
        }


Opener = Callable[[urllib.request.Request, float], Any]


def _open(request: urllib.request.Request, timeout: float) -> Any:
    # No proxies: a proxy variable must never route prompts off the machine.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    return opener.open(request, timeout=timeout)


class AnswerProvider(Protocol):
    """What the Atlas IA mode needs from a text generator.

    `external` tells whether text leaves this computer. For an external
    provider `rag.answer_events` withholds book passages, diagnostics and
    addresses; anything that does not declare the attribute counts as external.
    Only the local Ollama client exists: adding a real external provider is a
    separate decision (see docs/assistant/architecture.md).
    """

    external: bool

    def status(self) -> dict[str, Any]: ...
    def unload(self) -> None: ...
    def complete(self, messages: list[dict[str, str]], **options: Any) -> str: ...
    def chat(self, messages: list[dict[str, str]], **options: Any) -> Iterator[str]: ...


@dataclass
class OllamaClient:
    """Legacy, experimental and off by default: a model on this computer."""

    external: ClassVar[bool] = False
    url: str = DEFAULT_URL
    model: str = DEFAULT_MODEL
    num_ctx: int = 4096
    max_tokens: int = 600
    timeout: float = 180.0
    keep_alive: str = "2m"
    # Measured on the reference notebook (i5-1235U): 6 threads process the
    # prompt ~30% faster than Ollama's default and leave cores for NetAtlas.
    num_thread: int = 6
    opener: Opener = field(default=_open, repr=False)

    def __post_init__(self) -> None:
        self.url = local_url(self.url)
        self.model = local_model(self.model)

    # -- availability --------------------------------------------------------
    def _get(self, path: str, timeout: float = 3.0) -> Any:
        request = urllib.request.Request(self.url + path, method="GET")
        try:
            with self.opener(request, timeout) as response:
                return json.loads(response.read(1_000_000))
        except (OSError, ValueError) as exc:
            raise ModelUnavailable("Ollama local não está respondendo") from exc

    def status(self) -> dict[str, Any]:
        """Never raises: reports whether the configured local model can be used."""
        try:
            version = self._get("/api/version").get("version")
            tags = self._get("/api/tags").get("models", [])
            loaded = self._get("/api/ps").get("models", [])
        except ModelUnavailable as exc:
            return {"available": False, "reason": str(exc), "model": self.model}
        entry = next((m for m in tags if m.get("name") == self.model), None)
        if entry is None:
            return {
                "available": False,
                "reason": "modelo não instalado; o Atlas não baixa modelos",
                "model": self.model,
                "version": version,
            }
        if entry.get("remote_host") or entry.get("remote_model"):
            return {
                "available": False,
                "reason": "modelo remoto recusado",
                "model": self.model,
            }
        details = entry.get("details", {})
        return {
            "available": True,
            "model": self.model,
            "version": version,
            "parameters": details.get("parameter_size"),
            "quantization": details.get("quantization_level"),
            "size_bytes": entry.get("size"),
            "loaded": any(m.get("name") == self.model for m in loaded),
            "num_ctx": self.num_ctx,
            "max_tokens": self.max_tokens,
        }

    # -- generation ----------------------------------------------------------
    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        cancel: Event | None = None,
        max_tokens: int | None = None,
        temperature: float = 0.2,
        schema: dict[str, Any] | None = None,
        usage: Usage | None = None,
    ) -> Iterator[str]:
        """Stream answer text. Raises ModelUnavailable, Cancelled or TimeoutError."""
        body: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": True,
            "keep_alive": self.keep_alive,
            "options": {
                # The same num_ctx on every call: changing it reloads the model.
                "num_ctx": self.num_ctx,
                "num_thread": self.num_thread,
                "num_predict": max_tokens or self.max_tokens,
                "temperature": temperature,
                "top_p": 0.9,
                # The 2B model can loop on one sentence; penalize recent repeats.
                "repeat_penalty": 1.15,
                "repeat_last_n": 256,
            },
        }
        if schema is not None:
            body["format"] = schema
        request = urllib.request.Request(
            self.url + "/api/chat",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        usage = usage if usage is not None else Usage()
        started = time.monotonic()
        deadline = started + self.timeout
        try:
            response = self.opener(request, self.timeout)
        except urllib.error.HTTPError as exc:
            raise ModelUnavailable(_http_reason(exc)) from exc
        except OSError as exc:
            if isinstance(getattr(exc, "reason", None), TimeoutError):
                raise TimeoutError("tempo limite do modelo esgotado") from exc
            raise ModelUnavailable("Ollama local não está respondendo") from exc
        finished = False
        with response:
            for raw in response:
                if cancel is not None and cancel.is_set():
                    raise Cancelled("geração cancelada")
                if time.monotonic() > deadline:
                    raise TimeoutError("tempo limite do modelo esgotado")
                try:
                    data = json.loads(raw)
                except ValueError:
                    continue
                if data.get("error"):
                    raise ModelUnavailable("o modelo local recusou a solicitação")
                text = data.get("message", {}).get("content", "")
                if text:
                    if usage.first_token_seconds is None:
                        usage.first_token_seconds = time.monotonic() - started
                    yield text
                if data.get("done"):
                    usage.load_seconds = data.get("load_duration", 0) / 1e9
                    usage.prompt_tokens = data.get("prompt_eval_count", 0)
                    usage.answer_tokens = data.get("eval_count", 0)
                    seconds = data.get("eval_duration", 0) / 1e9
                    if seconds > 0:
                        usage.tokens_per_second = usage.answer_tokens / seconds
                    usage.stop_reason = data.get("done_reason")
                    finished = True
                    break
        usage.total_seconds = time.monotonic() - started
        if not finished:
            # The model process died mid-answer (seen with the kernel OOM
            # killer): never present a cut answer as complete.
            raise ModelUnavailable("a geração foi interrompida pelo servidor do modelo")

    def complete(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        return "".join(self.chat(messages, **kwargs))

    def unload(self) -> None:
        """Ask Ollama to free the model memory now (best effort)."""
        body = json.dumps({"model": self.model, "keep_alive": 0}).encode()
        request = urllib.request.Request(
            self.url + "/api/generate",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with self.opener(request, 10.0) as response:
                response.read(10_000)
        except OSError:
            pass


def _http_reason(exc: urllib.error.HTTPError) -> str:
    if exc.code == 404:
        return "modelo não instalado; o Atlas não baixa modelos"
    return "o modelo local recusou a solicitação"
