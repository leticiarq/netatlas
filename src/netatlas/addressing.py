"""Deterministic IP calculations backed by the standard ipaddress library."""

from __future__ import annotations

import ipaddress
from typing import Any

from netatlas.interfaces import DiagnosticsError

type Address = ipaddress.IPv4Address | ipaddress.IPv6Address
type Network = ipaddress.IPv4Network | ipaddress.IPv6Network


def parse_address(value: str) -> Address:
    """Validate a literal IP address, without DNS or interface zone identifiers."""
    try:
        if "%" in value:
            raise ValueError("use --interface separadamente para a zona IPv6")
        return ipaddress.ip_address(value)
    except ValueError as exc:
        raise DiagnosticsError(f"endereço IP inválido: {value}") from exc


def parse_network(value: str, *, strict: bool = True) -> Network:
    """Validate a network with an explicit prefix or contiguous IPv4 netmask."""
    try:
        if "/" not in value or "%" in value:
            raise ValueError("prefixo obrigatório")
        return ipaddress.ip_network(value, strict=strict)
    except ValueError as exc:
        raise DiagnosticsError(f"rede inválida: {value}: {exc}") from exc


def classify(value: str) -> dict[str, Any]:
    """Expose independent standard-library classifications, not reachability."""
    address = parse_address(value)
    return {
        "address": str(address),
        "version": address.version,
        "decimal": int(address),
        "binary": f"{int(address):0{address.max_prefixlen}b}",
        "is_global": address.is_global,
        "is_private": address.is_private,
        "is_loopback": address.is_loopback,
        "is_link_local": address.is_link_local,
        "is_multicast": address.is_multicast,
        "is_unspecified": address.is_unspecified,
        "is_reserved": address.is_reserved,
    }


def from_binary(bits: str) -> str:
    """Convert exactly 32 or 128 bits into IPv4 or IPv6 text."""
    if len(bits) not in (32, 128) or set(bits) - {"0", "1"}:
        raise DiagnosticsError("binário deve conter exatamente 32 ou 128 bits")
    constructor = ipaddress.IPv4Address if len(bits) == 32 else ipaddress.IPv6Address
    return str(constructor(int(bits, 2)))


def _host_bounds(network: Network) -> tuple[int, int]:
    first, last = int(network.network_address), int(network.broadcast_address)
    if network.prefixlen >= network.max_prefixlen - 1:
        return first, last
    return first + 1, last - 1 if network.version == 4 else last


def subnet(value: str) -> dict[str, Any]:
    """Calculate network information without enumerating the address space."""
    network = parse_network(value, strict=False)
    first, last = _host_bounds(network)
    constructor = (
        ipaddress.IPv4Address if network.version == 4 else ipaddress.IPv6Address
    )
    return {
        "input": value,
        "cidr": str(network),
        "version": network.version,
        "network_address": str(network.network_address),
        "prefix": network.prefixlen,
        "netmask": str(network.netmask),
        "broadcast": str(network.broadcast_address)
        if network.version == 4 and network.prefixlen < 31
        else None,
        "first_address": str(network.network_address),
        "last_address": str(network.broadcast_address),
        "total_addresses": network.num_addresses,
        "first_host": str(constructor(first)),
        "last_host": str(constructor(last)),
        "host_count": last - first + 1,
        "host_policy": (
            "ipaddress.hosts: /31 e /127 incluem ambos; /32 e /128 incluem um"
        ),
    }


def cidr(
    values: list[str],
    *,
    new_prefix: int | None = None,
    supernet_prefix: int | None = None,
) -> dict[str, Any]:
    """Collapse CIDRs, report overlaps, and optionally split or find a supernet."""
    if not 1 <= len(values) <= 256:
        raise DiagnosticsError("informe entre 1 e 256 redes")
    networks = [parse_network(value) for value in values]
    if len({network.version for network in networks}) != 1:
        raise DiagnosticsError("operação CIDR requer redes da mesma família")
    if new_prefix is not None and supernet_prefix is not None:
        raise DiagnosticsError("escolha subdivisão ou super-rede")
    result: dict[str, Any] = {
        "collapsed": [
            str(network) for network in ipaddress.collapse_addresses(networks)
        ],
        "overlaps": [
            {"left": str(left), "right": str(right)}
            for index, left in enumerate(networks)
            for right in networks[index + 1 :]
            if left.overlaps(right)
        ],
    }
    if new_prefix is not None or supernet_prefix is not None:
        if len(networks) != 1:
            raise DiagnosticsError("subdivisão/super-rede requer exatamente uma rede")
        network = networks[0]
        if new_prefix is not None:
            if not network.prefixlen <= new_prefix <= network.max_prefixlen:
                raise DiagnosticsError(
                    "novo prefixo deve ser maior ou igual ao original"
                )
            if 2 ** (new_prefix - network.prefixlen) > 256:
                raise DiagnosticsError("subdivisão excede 256 redes")
            result["subnets"] = [
                str(item) for item in network.subnets(new_prefix=new_prefix)
            ]
        if supernet_prefix is not None:
            if not 0 <= supernet_prefix <= network.prefixlen:
                raise DiagnosticsError(
                    "prefixo da super-rede deve ser menor ou igual ao original"
                )
            result["supernet"] = str(network.supernet(new_prefix=supernet_prefix))
    return result


def vlsm(
    pool: str, requirements: list[int], *, point_to_point: bool = False
) -> dict[str, Any]:
    """Allocate largest demands first, preserving request indices in the result."""
    network = parse_network(pool)
    if not 1 <= len(requirements) <= 256 or any(
        type(count) is not int or count < 1 for count in requirements
    ):
        raise DiagnosticsError("informe de 1 a 256 demandas inteiras positivas")
    demands = []
    for index, count in enumerate(requirements):
        if network.version == 4:
            size = count if point_to_point and count <= 2 else count + 2
        else:
            size = count if count <= 2 else count + 1
        bits = (size - 1).bit_length()
        if bits > network.max_prefixlen - network.prefixlen:
            raise DiagnosticsError("demanda não cabe na rede disponível")
        demands.append((index, count, bits))
    cursor = int(network.network_address)
    end = cursor + network.num_addresses
    allocations = []
    for index, count, bits in sorted(demands, key=lambda item: (-item[2], item[0])):
        size = 1 << bits
        aligned = (cursor + size - 1) // size * size
        if aligned + size > end:
            raise DiagnosticsError("demandas VLSM excedem a capacidade da rede")
        constructor = (
            ipaddress.IPv4Network if network.version == 4 else ipaddress.IPv6Network
        )
        allocated = constructor((aligned, network.max_prefixlen - bits))
        allocations.append(
            {"request_index": index, "requested_hosts": count, **subnet(str(allocated))}
        )
        cursor = aligned + size
    return {
        "pool": str(network),
        "point_to_point": point_to_point,
        "allocations": allocations,
    }
