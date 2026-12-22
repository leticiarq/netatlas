"""Command-line entry point for NetAtlas."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from netatlas import __version__


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser, ready for commands added by future milestones."""
    parser = argparse.ArgumentParser(
        prog="netatlas",
        description="Ferramentas para compreender e administrar redes autorizadas.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_subparsers(dest="command", metavar="COMANDO")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return its process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 0

    parser.error(f"comando não implementado: {args.command}")
    return 2
