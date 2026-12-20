"""Command-line entry point. Subcommands get added as modules are built."""

from __future__ import annotations

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(prog="mimic", description="Voice cloning from your own voice.")
    parser.add_subparsers(dest="command")
    # Planned: mimic eval | mimic clone | mimic generate | mimic ui
    parser.parse_args()
    parser.print_help()


if __name__ == "__main__":
    main()
