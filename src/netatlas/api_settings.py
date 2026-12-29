"""Server-owned API configuration and network authorization boundaries."""

from __future__ import annotations

import ipaddress
import os
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator

DEFAULT_STATE_DIR = Path.home() / ".local/state/netatlas/api"


class Settings(BaseModel):
    """Environment configuration; never writable through HTTP."""

    model_config = ConfigDict(extra="forbid")
    state_dir: Path = DEFAULT_STATE_DIR
    # Atlas private knowledge base (imported documents and their index).
    # Default: ~/.local/state/netatlas/knowledge (same as the CLI) with the
    # default state_dir; otherwise a "knowledge" directory inside state_dir.
    knowledge_dir: Path | None = None
    atlas_enabled: bool = True
    # Semantic search is used only if its optional extra, model and vectors exist.
    atlas_semantic_enabled: bool = True
    # Atlas IA is off by default. The only provider is a legacy, experimental
    # local Ollama; NetAtlas never starts it, and nothing else depends on it.
    atlas_ai_enabled: bool = False
    atlas_ollama_url: str = "http://127.0.0.1:11434"
    atlas_model: str = "qwen3-vl:2b-instruct"
    atlas_num_ctx: int = Field(default=4096, ge=2048, le=8192)
    atlas_max_tokens: int = Field(default=600, ge=128, le=1024)
    atlas_timeout: int = Field(default=240, ge=30, le=600)
    atlas_num_thread: int = Field(default=6, ge=1, le=32)
    atlas_keep_alive: str = Field(default="2m", pattern=r"^(0|[1-9][0-9]{0,3}[sm])$")
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1024, le=65535)
    token: SecretStr = SecretStr("")
    allow_remote: bool = False
    allowed_networks: list[str] = Field(default_factory=list, max_length=64)
    allowed_ports: list[int] = Field(default_factory=list, max_length=64)
    cors_origins: list[str] = Field(default_factory=list, max_length=16)
    requests_per_minute: int = Field(default=60, ge=1, le=600)
    max_body_bytes: int = Field(default=2_000_000, ge=1024, le=4_000_000)
    retention_rows: int = Field(default=1000, ge=1, le=10000)

    @model_validator(mode="after")
    def validate_policy(self) -> Settings:
        from netatlas.atlas.llm import local_model, local_url

        self.atlas_ollama_url = local_url(self.atlas_ollama_url)
        self.atlas_model = local_model(self.atlas_model)
        address = ipaddress.ip_address(self.host)
        if not address.is_loopback and not self.allow_remote:
            raise ValueError("bind remoto requer NETATLAS_ALLOW_REMOTE=true")
        if len(self.token.get_secret_value()) < 32:
            raise ValueError("NETATLAS_TOKEN requer pelo menos 32 caracteres")
        for network in self.allowed_networks:
            ipaddress.ip_network(network, strict=True)
        if any(not 1 <= port <= 65535 for port in self.allowed_ports):
            raise ValueError("porta autorizada inválida")
        for origin in self.cors_origins:
            parsed = urlsplit(origin)
            if (
                parsed.scheme not in {"http", "https"}
                or not parsed.hostname
                or "*" in origin
                or parsed.username
                or parsed.password
                or parsed.path
                or parsed.query
                or parsed.fragment
            ):
                raise ValueError("CORS requer origens explícitas sem caminho")
        return self

    @classmethod
    def from_env(cls) -> Settings:
        """Read only recognized NETATLAS variables, failing closed on typos."""
        values: dict[str, object] = {}
        known = {f"NETATLAS_{name.upper()}" for name in cls.model_fields}
        if any(key.startswith("NETATLAS_") and key not in known for key in os.environ):
            raise ValueError("variável NETATLAS desconhecida")
        list_fields = {"allowed_networks", "allowed_ports", "cors_origins"}
        for name in cls.model_fields:
            value = os.environ.get(f"NETATLAS_{name.upper()}")
            if value is not None:
                values[name] = (
                    (value.split(",") if value else [])
                    if name in list_fields
                    else value
                )
        return cls.model_validate(values)

    @property
    def knowledge_path(self) -> Path:
        if self.knowledge_dir is not None:
            return self.knowledge_dir
        if self.state_dir == DEFAULT_STATE_DIR:
            return DEFAULT_STATE_DIR.parent / "knowledge"
        return self.state_dir / "knowledge"

    def authorize(self, host: str, port: int | None = None) -> str:
        """Allow literal unicast IPs only; no DNS rebinding or implicit resolver."""
        try:
            if "%" in host:
                raise ValueError
            ip = ipaddress.ip_address(host)
        except ValueError:
            raise PermissionError("destino requer IP literal autorizado") from None
        if (
            ip.is_multicast
            or ip.is_unspecified
            or ip.is_link_local
            or ip.is_reserved
            or getattr(ip, "ipv4_mapped", None) is not None
            or not any(ip in ipaddress.ip_network(n) for n in self.allowed_networks)
            or (port is not None and port not in self.allowed_ports)
        ):
            raise PermissionError("destino ou porta fora do escopo autorizado")
        return str(ip)
