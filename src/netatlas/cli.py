"""Command-line entry point for NetAtlas."""

from __future__ import annotations

import argparse
import json
import signal
from collections.abc import Sequence
from pathlib import Path
from threading import Event

from netatlas import __version__
from netatlas.addressing import cidr, classify, from_binary, subnet, vlsm
from netatlas.atlas import cli as knowledge_cli
from netatlas.atlas.documents import KnowledgeError
from netatlas.diagnostics import observed_rates, performance, ping, throughput
from netatlas.discovery import devices, scan
from netatlas.dns_protocol import dns_check
from netatlas.interfaces import DiagnosticsError, default_gateway, list_interfaces
from netatlas.monitor_store import load_config
from netatlas.monitoring import report as monitor_report
from netatlas.monitoring import run_monitor
from netatlas.packets import PROTOCOLS, analyze, capture
from netatlas.protocols import http_check, tcp_check, tls_check, udp_check, web_check
from netatlas.routing import route_for, routing_table, trace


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
    web_parser = actions.add_parser("web", help="diagnóstico DNS/ICMP/TCP/TLS/HTTP")
    web_parser.add_argument("url", metavar="URL")
    web_parser.add_argument("--timeout", type=float, default=5.0)
    web_parser.add_argument("--max-bytes", type=int, default=4096)
    for action in (ping_parser, performance_parser, throughput_parser, web_parser):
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
    addressing = commands.add_parser("addressing", help="cálculos IPv4/IPv6 e VLSM")
    address_actions = addressing.add_subparsers(dest="address_action", required=True)
    subnet_parser = address_actions.add_parser(
        "subnet", help="calcular rede e intervalo"
    )
    subnet_parser.add_argument("network", metavar="REDE")
    address_parser = address_actions.add_parser(
        "address", help="validar e classificar IP"
    )
    address_parser.add_argument("address", metavar="IP")
    binary_parser = address_actions.add_parser(
        "from-binary", help="converter bits para IP"
    )
    binary_parser.add_argument("bits", metavar="BITS")
    cidr_parser = address_actions.add_parser("cidr", help="agregar e comparar redes")
    cidr_parser.add_argument("networks", nargs="+", metavar="REDE")
    cidr_options = cidr_parser.add_mutually_exclusive_group()
    cidr_options.add_argument("--new-prefix", type=int)
    cidr_options.add_argument("--supernet-prefix", type=int)
    vlsm_parser = address_actions.add_parser(
        "vlsm", help="planejar sub-redes por demanda"
    )
    vlsm_parser.add_argument("--network", required=True, metavar="REDE")
    vlsm_parser.add_argument("--hosts", nargs="+", type=int, required=True)
    vlsm_parser.add_argument("--point-to-point", action="store_true")
    routing = commands.add_parser(
        "routing", help="tabela, consulta e rastreio de rotas"
    )
    route_actions = routing.add_subparsers(dest="route_action", required=True)
    route_actions.add_parser("table", help="listar tabelas IPv4/IPv6")
    get_parser = route_actions.add_parser("get", help="consultar rota do kernel")
    get_parser.add_argument("destination", metavar="DESTINO")
    get_parser.add_argument("--interface")
    trace_parser = route_actions.add_parser("trace", help="traceroute UDP autorizado")
    trace_parser.add_argument("destination", metavar="DESTINO")
    trace_parser.add_argument("--authorized", required=True, action="store_true")
    trace_parser.add_argument("--max-hops", type=int, default=16)
    trace_parser.add_argument("--queries", type=int, default=1)
    trace_parser.add_argument("--timeout", type=float, default=1.0)
    trace_parser.add_argument("--interval", type=float, default=0.2)
    trace_parser.add_argument("--interface")
    packets = commands.add_parser("packets", help="análise PCAP e captura restrita")
    actions = packets.add_subparsers(dest="packet_action", required=True)
    actions.add_parser("interfaces", help="interfaces locais disponíveis")
    live = actions.add_parser("capture", help="capturar SYN IPv4 sem payload")
    live.add_argument("--interface", required=True)
    live.add_argument("--authorized", action="store_true", required=True)
    live.add_argument("--duration", type=float, default=5)
    live.add_argument("--count", type=int, default=1000)
    for name in ("analyze", "statistics"):
        offline = actions.add_parser(name, help="ler PCAP Ethernet clássico")
        offline.add_argument("file", type=Path)
        offline.add_argument("--count", type=int, default=1000)
        offline.add_argument("--protocol", choices=PROTOCOLS)
        offline.add_argument("--host")
        offline.add_argument("--port", type=int)
    monitor = commands.add_parser(
        "monitor", help="monitoramento periódico e auditoria básica"
    )
    monitor_actions = monitor.add_subparsers(dest="monitor_action", required=True)
    run = monitor_actions.add_parser("run", help="executar ciclos autorizados")
    run.add_argument("--config", type=Path, required=True)
    run.add_argument("--authorized", action="store_true", required=True)
    run.add_argument("--cycles", type=int, default=1)
    saved = monitor_actions.add_parser("report", help="resumo offline do histórico")
    for action in (run, saved):
        action.add_argument("--state-file", type=Path)
    _add_protocol_parser(commands)
    knowledge_cli.add_parser(commands)
    return parser


def _add_protocol_parser(commands: argparse._SubParsersAction) -> None:
    parser = commands.add_parser(
        "protocols", help="diagnosticar protocolos autorizados"
    )
    actions = parser.add_subparsers(dest="protocol_action", required=True)
    tcp = actions.add_parser("tcp", help="estabelecimento TCP")
    udp = actions.add_parser("udp", help="consulta UDP específica DNS ou echo")
    for action in (tcp, udp):
        action.add_argument("host", metavar="HOST")
        action.add_argument("port", type=int, metavar="PORTA")
    udp.add_argument("--protocol", choices=("dns", "echo"), default="dns")
    udp.add_argument("--domain", default="example.test")
    dns = actions.add_parser("dns", help="consultar A/AAAA/CNAME/MX/TXT")
    dns.add_argument("domain", metavar="DOMINIO")
    dns.add_argument(
        "--type",
        nargs="+",
        choices=("A", "AAAA", "CNAME", "MX", "TXT"),
        dest="record_types",
    )
    dns.add_argument("--server", help="IP literal do resolvedor autorizado")
    dns.add_argument("--port", type=int, default=53)
    http = actions.add_parser("http", help="GET HTTP/HTTPS sem seguir redirecionamento")
    http.add_argument("url", metavar="URL")
    http.add_argument("--max-bytes", type=int, default=4096)
    tls = actions.add_parser("tls", help="validar TLS, certificado e hostname")
    tls.add_argument("host", metavar="HOST")
    tls.add_argument("--port", type=int, default=443)
    for action in (tcp, udp, dns, http, tls):
        action.add_argument("--authorized", required=True, action="store_true")
        action.add_argument("--timeout", type=float, default=5.0)


def _monitor_result(args: argparse.Namespace) -> object:
    if args.monitor_action == "report":
        return monitor_report(args.state_file)
    config = load_config(args.config)
    stop = Event()
    previous = signal.getsignal(signal.SIGTERM)
    signal.signal(signal.SIGTERM, lambda signum, frame: stop.set())
    try:
        return run_monitor(
            config,
            authorized=args.authorized,
            path=args.state_file,
            cycles=args.cycles,
            stop=stop,
        )
    finally:
        signal.signal(signal.SIGTERM, previous)


def _protocol_result(args: argparse.Namespace) -> object:
    options = {"authorized": args.authorized, "timeout": args.timeout}
    if args.protocol_action == "tcp":
        return tcp_check(args.host, args.port, **options)
    if args.protocol_action == "udp":
        return udp_check(
            args.host, args.port, protocol=args.protocol, domain=args.domain, **options
        )
    if args.protocol_action == "dns":
        return dns_check(
            args.domain,
            record_types=args.record_types,
            server=args.server,
            port=args.port,
            **options,
        )
    if args.protocol_action == "http":
        return http_check(args.url, max_bytes=args.max_bytes, **options)
    return tls_check(args.host, port=args.port, **options)


def _addressing_result(args: argparse.Namespace) -> object:
    if args.address_action == "subnet":
        return subnet(args.network)
    if args.address_action == "address":
        return classify(args.address)
    if args.address_action == "from-binary":
        return {"address": from_binary(args.bits)}
    if args.address_action == "cidr":
        return cidr(
            args.networks,
            new_prefix=args.new_prefix,
            supernet_prefix=args.supernet_prefix,
        )
    return vlsm(args.network, args.hosts, point_to_point=args.point_to_point)


def _routing_result(args: argparse.Namespace) -> object:
    if args.route_action == "table":
        return routing_table()
    if args.route_action == "get":
        return route_for(args.destination, args.interface)
    return trace(
        args.destination,
        authorized=args.authorized,
        max_hops=args.max_hops,
        queries=args.queries,
        timeout=args.timeout,
        interval=args.interval,
        interface=args.interface,
    )


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return its process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 0

    try:
        if args.command == "knowledge":
            result = knowledge_cli.run(args)
        elif args.command == "monitor":
            result = _monitor_result(args)
        elif args.command == "packets":
            if args.packet_action == "interfaces":
                result = list_interfaces()
            elif args.packet_action == "capture":
                result = capture(
                    args.interface,
                    authorized=args.authorized,
                    duration=args.duration,
                    count=args.count,
                )
            else:
                result = analyze(
                    args.file,
                    count=args.count,
                    protocol=args.protocol,
                    host=args.host,
                    port=args.port,
                )
                if args.packet_action == "statistics":
                    result = {k: v for k, v in result.items() if k != "packets"}
        elif args.command == "interfaces":
            result = list_interfaces()
        elif args.command == "gateway":
            result = default_gateway()
        elif args.command == "addressing":
            result = _addressing_result(args)
        elif args.command == "routing":
            result = _routing_result(args)
        elif args.command == "protocols":
            result = _protocol_result(args)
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
        elif args.action == "web":
            result = web_check(
                args.url,
                authorized=args.authorized,
                timeout=args.timeout,
                max_bytes=args.max_bytes,
            )
        else:
            result = throughput(
                args.destination, args.port, args.duration, args.bitrate_mbps
            )
    except (DiagnosticsError, KnowledgeError) as exc:
        parser.exit(1, f"netatlas: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
