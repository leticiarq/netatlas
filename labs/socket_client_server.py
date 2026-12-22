"""Single-exchange TCP/UDP echo lab bound strictly to IPv4 loopback."""

from __future__ import annotations

import argparse
import socket
import time


def server(protocol: str, port: int) -> None:
    """Handle one local client or datagram, with a ten second timeout."""
    kind = socket.SOCK_STREAM if protocol == "tcp" else socket.SOCK_DGRAM
    with socket.socket(socket.AF_INET, kind) as listener:
        listener.settimeout(10)
        listener.bind(("127.0.0.1", port))
        print(f"Aguardando um cliente {protocol} em 127.0.0.1:{port}", flush=True)
        if protocol == "tcp":
            listener.listen(1)
            connection, _ = listener.accept()
            with connection:
                deadline = time.monotonic() + 10
                data = b""
                while len(data) < 1024 and not data.endswith(b"\n"):
                    connection.settimeout(max(0.001, deadline - time.monotonic()))
                    part = connection.recv(1024 - len(data))
                    if not part:
                        break
                    data += part
                    if time.monotonic() >= deadline:
                        raise TimeoutError("tempo de leitura do laboratório esgotado")
                connection.sendall(data)
        else:
            data, endpoint = listener.recvfrom(1024)
            listener.sendto(data, endpoint)


def client(protocol: str, port: int) -> None:
    """Send one fixed synthetic payload to the local lab server."""
    kind = socket.SOCK_STREAM if protocol == "tcp" else socket.SOCK_DGRAM
    payload = b"NetAtlas local socket lab\n"
    with socket.socket(socket.AF_INET, kind) as connection:
        connection.settimeout(3)
        connection.connect(("127.0.0.1", port))
        if protocol == "tcp":
            connection.sendall(payload)
            chunks = b""
            while len(chunks) < len(payload):
                data = connection.recv(len(payload) - len(chunks))
                if not data:
                    break
                chunks += data
            response = chunks
        else:
            connection.send(payload)
            response = connection.recv(1024)
    print(f"Echo confirmado: {response == payload}")


def main() -> None:
    """Run only when requested explicitly; this lab is outside repository checks."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("server", "client"))
    parser.add_argument("protocol", choices=("tcp", "udp"))
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("porta deve estar entre 1024 e 65535")
    try:
        (server if args.mode == "server" else client)(args.protocol, args.port)
    except OSError as exc:
        parser.exit(1, f"lab: {exc}\n")


if __name__ == "__main__":
    main()
