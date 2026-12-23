"""Write a synthetic SYN PCAP for offline comparison; never opens a socket."""

import struct
from pathlib import Path


def checksum(data: bytes) -> int:
    """Internet checksum over an even-length synthetic header."""
    value = sum(struct.unpack(f"!{len(data) // 2}H", data))
    while value >> 16:
        value = (value & 65535) + (value >> 16)
    return (~value) & 65535


def synthetic_pcap() -> bytes:
    """Ethernet / IPv4 / TCP SYN, documentation addresses only."""
    source = bytes([192, 0, 2, 1])
    destination = bytes([192, 0, 2, 2])
    tcp = struct.pack("!HHIIBBHHH", 12345, 80, 1, 0, 80, 2, 1024, 0, 0)
    pseudo = source + destination + struct.pack("!BBH", 0, 6, 20)
    tcp = tcp[:16] + struct.pack("!H", checksum(pseudo + tcp)) + tcp[18:]
    ip = struct.pack("!BBHHHBBH4s4s", 69, 0, 40, 1, 0, 64, 6, 0, source, destination)
    ip = ip[:10] + struct.pack("!H", checksum(ip)) + ip[12:]
    packet = bytes.fromhex("0200000000020200000000010800") + ip + tcp
    return (
        struct.pack("<IHHIIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1)
        + struct.pack("<IIII", 1, 0, len(packet), len(packet))
        + packet
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.output.open("xb") as stream:
        stream.write(synthetic_pcap())
