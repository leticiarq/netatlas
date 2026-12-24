"""Strict transport schemas; engine payloads retain their existing versioned shape."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    StringConstraints,
    model_validator,
)


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Destination(Input):
    host: str = Field(min_length=1, max_length=253)
    timeout: float = Field(default=2, ge=0.5, le=5)


class ProtocolRequest(Destination):
    protocol: Literal["tcp", "udp_dns", "tls", "http", "https", "dns"]
    port: int = Field(ge=1, le=65535)
    domain: str = Field(default="example.test", min_length=1, max_length=253)
    # DNS only: a subset of the engine's record types; omitted means all five.
    record_types: list[Literal["A", "AAAA", "CNAME", "MX", "TXT"]] | None = Field(
        default=None, min_length=1, max_length=5
    )

    @model_validator(mode="after")
    def _record_types_for_dns(self) -> ProtocolRequest:
        if self.record_types is None:
            return self
        if self.protocol != "dns":
            raise ValueError("record_types só se aplica ao protocolo dns")
        if len(set(self.record_types)) != len(self.record_types):
            raise ValueError("record_types não pode repetir tipos")
        return self


class TraceRequest(Destination):
    timeout: float = Field(default=1, ge=0.5, le=3)
    max_hops: int = Field(default=8, ge=1, le=16)


class SubnetRequest(Input):
    network: str = Field(min_length=1, max_length=64)


class AddressRequest(Input):
    address: str = Field(min_length=1, max_length=64)


class CIDRRequest(Input):
    networks: list[str] = Field(min_length=1, max_length=256)
    new_prefix: int | None = Field(default=None, ge=0, le=128)
    supernet_prefix: int | None = Field(default=None, ge=0, le=128)


class VLSMRequest(Input):
    network: str = Field(min_length=1, max_length=64)
    # Decimal text preserves host counts beyond JavaScript integer precision.
    requirements: list[
        int | Annotated[str, StringConstraints(pattern=r"^[1-9][0-9]{0,38}$")]
    ] = Field(min_length=1, max_length=256)
    point_to_point: bool = False


class PacketRequest(Input):
    pcap_base64: str = Field(min_length=1, max_length=1_500_000)
    count: int = Field(default=100, ge=1, le=1000)
    protocol: (
        Literal["Ethernet", "ARP", "IPv4", "IPv6", "ICMP", "TCP", "UDP", "DNS"] | None
    ) = None
    host: str | None = Field(default=None, max_length=64)
    port: int | None = Field(default=None, ge=0, le=65535)


class ServiceRequest(Input):
    protocol: Literal["tcp", "tls", "udp_dns"]
    port: int = Field(ge=1, le=65535)
    expected: Literal["available", "closed"] = "available"
    min_tls_version: Literal["TLSv1.2", "TLSv1.3"] = "TLSv1.2"


class TargetRequest(Input):
    host: str = Field(min_length=1, max_length=253)
    icmp: bool = True
    services: list[ServiceRequest] = Field(default_factory=list, max_length=4)


class ThresholdRequest(Input):
    latency_ms: float = 100
    loss_percent: float = 20
    utilization_percent: float = 80
    tls_expiry_days: float = 30
    latency_factor: float = 2
    consecutive: int = 2
    require_tls: bool = False


class MonitorConfiguration(Input):
    targets: list[TargetRequest] = Field(default_factory=list, max_length=4)
    interfaces: list[str] = Field(default_factory=list, max_length=2)
    neighbors: bool = False
    wireless: bool = False
    interval_seconds: float = Field(default=5, ge=5, le=5)
    timeout_seconds: float = Field(default=2, ge=0.2, le=2)
    retention_days: int = Field(default=7, ge=1, le=90)
    max_samples: int = Field(default=100, ge=1, le=100)
    thresholds: ThresholdRequest = Field(default_factory=ThresholdRequest)


class MonitorRequest(Input):
    config: MonitorConfiguration


class Result(BaseModel):
    schema_version: Literal[1] = 1
    data: JsonValue


class Record(Result):
    id: int
    created_at: str


class Page(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[Record]


class Error(BaseModel):
    error: str
