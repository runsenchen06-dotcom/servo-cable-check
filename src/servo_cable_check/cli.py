"""Command-line interface."""

from __future__ import annotations

import argparse
import json
import sys

from .core import check_cable_model, check_selection


def _print(result, as_json: bool) -> int:
    if as_json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        for item in result.items:
            print(f"  {item['role']}: {item['model']}  ({item['note']})")
        for note in result.notes:
            print(f"  note: {note}")
        for warning in result.warnings:
            print(f"  WARNING: {warning}")
        for error in result.errors:
            print(f"  ERROR: {error}")
        print("OK" if result.ok else "NOT OK")
    return 0 if result.ok else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="servo-cable-check",
        description="Check Mitsubishi HG-series servo cable selections "
                    "and single cable part numbers against manual data.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sel = sub.add_parser("select", help="select cables for a motor at a distance")
    sel.add_argument("--motor", required=True, help="e.g. HG-KR73BJK, HG-SR1524B")
    sel.add_argument("--amplifier", help="e.g. MR-J4-70B (optional, checked if given)")
    sel.add_argument("--distance", type=float, required=True, help="cable run in metres")
    sel.add_argument("--brake", action="store_true", help="motor has electromagnetic brake")
    sel.add_argument("--lead", default="A1", choices=["A1", "A2"],
                     help="A1 load-side / A2 opposite-load-side lead-out (KR/MR)")
    sel.add_argument("--flex", default="H", choices=["H", "L"],
                     help="H high-flex-life / L standard")
    sel.add_argument("--encoder-route", default="j3ens", choices=["j3ens", "ekcbl"])
    sel.add_argument("--json", action="store_true")

    chk = sub.add_parser("check-model", help="validate one cable part number (BOM line)")
    chk.add_argument("model", help="e.g. MR-J3ENSCBL50M-H")
    chk.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    if args.command == "select":
        result = check_selection(
            motor=args.motor,
            amplifier=args.amplifier,
            distance_m=args.distance,
            brake=args.brake,
            lead=args.lead,
            flex=args.flex,
            encoder_route=args.encoder_route,
        )
    else:
        result = check_cable_model(args.model)
    return _print(result, args.json)


if __name__ == "__main__":
    sys.exit(main())
