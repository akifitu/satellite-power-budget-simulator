"""CLI for the satellite power budget simulator project."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from .data import load_dataset
from .export import export_reports
from .simulate import simulate_dataset


def build_parser() -> argparse.ArgumentParser:
    """Build the command line parser."""
    parser = argparse.ArgumentParser(
        prog="sat-power-sim",
        description="Simulate satellite power budget scenarios and export review artifacts.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    simulate_parser = subparsers.add_parser("simulate", help="Run the power-budget simulation and export reports.")
    simulate_parser.add_argument("--data-dir", default="data", help="Directory containing JSON source files.")
    simulate_parser.add_argument("--export-dir", help="Directory where report artifacts should be written.")
    return parser


def run(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return an exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "simulate":
        dataset = load_dataset(Path(args.data_dir))
        result = simulate_dataset(dataset)
        _print_summary(result)
        if args.export_dir:
            export_reports(result, Path(args.export_dir))
            print(f"Reports exported to: {args.export_dir}")
        return 1 if result.errors else 0

    parser.error("Unknown command.")
    return 2


def _print_summary(result) -> None:
    summary = result.summary
    print("Power budget summary")
    print(f"  Satellite: {summary.get('satellite_name', 'n/a')}")
    print(f"  Scenarios: {summary['scenario_count']}")
    print(f"  Passing scenarios: {summary['passing_count']}")
    print(f"  Failing scenarios: {summary['failing_count']}")
    if "worst_scenario_name" in summary:
        print(
            "  Worst-case scenario: "
            f"{summary['worst_scenario_name']} ({summary['worst_scenario_id']}) "
            f"with minimum SOC {summary['worst_minimum_soc_percent']}%"
        )
    print(f"  Errors: {summary['error_count']}")
    print(f"  Warnings: {summary['warning_count']}")
    if result.errors:
        print("Validation errors:")
        for message in result.errors:
            print(f"  - {message}")
    if result.warnings:
        print("Validation warnings:")
        for message in result.warnings:
            print(f"  - {message}")


if __name__ == "__main__":
    raise SystemExit(run())

