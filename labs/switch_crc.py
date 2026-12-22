"""Offline Ethernet switch learning and CRC error demonstration."""

import zlib


def forward(
    learned: dict[str, str],
    ports: tuple[str, ...],
    ingress: str,
    source: str,
    target: str,
) -> tuple[str, ...]:
    """Learn a source MAC and return output ports for one synthetic frame."""
    learned[source] = ingress
    if target in learned:
        return (learned[target],) if learned[target] != ingress else ()
    return tuple(port for port in ports if port != ingress)


def main() -> None:
    """Print forwarding and corruption examples without network I/O."""
    ports = ("p1", "p2", "p3")
    learned: dict[str, str] = {}
    a = "02:00:00:00:00:01"
    b = "02:00:00:00:00:02"
    print("A→B desconhecido:", forward(learned, ports, "p1", a, b))
    print("B→A conhecido:", forward(learned, ports, "p2", b, a))
    print("A→B conhecido:", forward(learned, ports, "p1", a, b))
    payload = b"quadro sintetico"
    crc = zlib.crc32(payload)
    damaged = bytearray(payload)
    damaged[0] ^= 1
    print("CRC original:", hex(crc))
    print("Quadro alterado detectado:", zlib.crc32(damaged) != crc)


if __name__ == "__main__":
    main()
