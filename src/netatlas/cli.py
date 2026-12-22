"""Command-line entry point for NetAtlas."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from netatlas import __version__
from netatlas.diagnostics import observed_rates, performance, ping, throughput
from netatlas.discovery import devices, scan
from netatlas.interfaces import DiagnosticsError, default_gateway, list_interfaces


def build_parser() -> argparse.ArgumentParser:
    """Build the local network diagnostics CLI."""
    parser = argparse.ArgumentParser(
        prog="netatlas",
        description="Ferramentas para compreender e administrar redes autorizadas.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    commands = parser.add_subparsers(dest="command", metavar="COMANDO")
    commands.add_parser("interfaces", help="listar interfaces locais")
    commands.add_parser("gateway", help="mostrar rotas padrão")
    diagnostics = commands.add_parser(
        "diagnostics", help="diagnósticos ativos autorizados"
    )
    actions = diagnostics.add_subparsers(dest="action", required=True)
    ping_parser = actions.add_parser("ping", help="sondar com ICMP Echo")
    ping_parser.add_argument("destination", metavar="DESTINO")
    ping_parser.add_argument("--count", type=int, default=4)
    ping_parser.add_argument("--interval", type=float, default=1.0)
    ping_parser.add_argument("--timeout", type=int, default=2)
    performance_parser = actions.add_parser("performance", help="relatório integrado")
    performance_parser.add_argument("destination", metavar="DESTINO")
    performance_parser.add_argument("--count", type=int, default=4)
    rates_parser = actions.add_parser("rates", help="taxa observada das interfaces")
    rates_parser.add_argument("--duration", type=float, default=1.0)
    throughput_parser = actions.add_parser("throughput", help="teste TCP com iperf3")
    throughput_parser.add_argument("destination", metavar="DESTINO")
    throughput_parser.add_argument("--port", type=int, default=5201)
    throughput_parser.add_argument("--duration", type=int, default=5)
    throughput_parser.add_argument("--bitrate-mbps", type=float, default=10.0)
    for action in (ping_parser, performance_parser, throughput_parser):
        action.add_argument(
            "--authorized",
            action="store_true",
            required=True,
            help="confirma controle ou autorização explícita do destino",
        )
    discovery = commands.add_parser("discovery", help="inventário e descoberta local")
    discovery_actions = discovery.add_subparsers(dest="discovery_action", required=True)
    devices_parser = discovery_actions.add_parser("devices", help="consultar vizinhos")
    devices_parser.add_argument("--interface")
    devices_parser.add_argument("--cached", action="store_true")
    scan_parser = discovery_actions.add_parser(
        "scan", help="sondar pequeno trecho local"
    )
    scan_parser.add_argument("network", metavar="REDE")
    scan_parser.add_argument("--interface", required=True)
    scan_parser.add_argument("--authorized", action="store_true", required=True)
    scan_parser.add_argument("--interval", type=float, default=0.2)
    scan_parser.add_argument("--timeout", type=int, default=1)
    for action in (devices_parser, scan_parser):
        action.add_argument("--state-file", type=Path)
        action.add_argument("--oui-file", type=Path)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return its process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 0

    try:
        if args.command == "interfaces":
            result = list_interfaces()
        elif args.command == "gateway":
            result = default_gateway()
        elif args.command == "discovery" and args.discovery_action == "devices":
            result = devices(
                interface=args.interface,
                cached=args.cached,
                state_path=args.state_file,
                oui_file=args.oui_file,
            )
        elif args.command == "discovery" and args.discovery_action == "scan":
            result = scan(
                args.network,
                args.interface,
                authorized=args.authorized,
                interval=args.interval,
                timeout=args.timeout,
                state_path=args.state_file,
                oui_file=args.oui_file,
            )
        elif args.action == "ping":
            result = ping(args.destination, args.count, args.interval, args.timeout)
        elif args.action == "performance":
            result = performance(args.destination, args.count)
        elif args.action == "rates":
            result = observed_rates(args.duration)
        else:
            result = throughput(
                args.destination, args.port, args.duration, args.bitrate_mbps
            )
    except DiagnosticsError as exc:
        parser.exit(1, f"netatlas: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
