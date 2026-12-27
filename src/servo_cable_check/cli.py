"""Command-line interface."""

from __future__ import annotations

import argparse
import json
import sys

from .core import check_cable_model, check_selection, select_motor


def _print(result, as_json: bool) -> int:
    if as_json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        for cand in result.candidates:
            line = (f"  {cand['motor']} + {cand['amplifier']} "
                    f"({cand['voltage_class']}, {cand['rated_output_w']} W, "
                    f"{cand['rated_torque_nm']:g} N·m @ "
                    f"{cand['rated_speed_rpm']} r/min, torque use "
                    f"{cand['torque_utilization_pct']:g}%")
            if "inertia_ratio" in cand:
                line += (f", inertia ratio {cand['inertia_ratio']:g}x "
                         f"(recommended <= {cand['inertia_ratio_limit']}x)")
            print(line + ")")
            for warning in cand["warnings"]:
                print(f"    WARNING: {warning}")
            cables = cand.get("cables")
            if cables:
                for item in cables["items"]:
                    print(f"    {item['role']}: {item['model']}  ({item['note']})")
                for warning in cables["warnings"]:
                    print(f"    WARNING: {warning}")
                for error in cables["errors"]:
                    print(f"    ERROR: {error}")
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


def _add_amp_type(parser, default=None) -> None:
    parser.add_argument("--amplifier-type", choices=["A", "B", "GF"],
                        default=default,
                        help="A pulse/analogue, B SSCNET fibre "
                             "(default), GF; same capacity, only "
                             "variants that exist in the manual. "
                             "SSCNET fibre options need type B")


def _add_sscnet(parser) -> None:
    parser.add_argument("--sscnet-distance", type=float,
                        help="controller to first amplifier in metres; "
                             "adds SSCNET fiber selection")
    parser.add_argument("--axes", type=int,
                        help="amplifiers in the SSCNET daisy chain")
    parser.add_argument("--amp-spacing", type=float, default=0.5,
                        help="amplifier-to-amplifier distance in metres "
                             "(default 0.5)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="servo-cable-check",
        description="Select Mitsubishi HG-series servo motors/amplifiers "
                    "and check cable selections and part numbers "
                    "against manual data.",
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
    sel.add_argument("--encoder-route", default="j3ens",
                     choices=["j3ens", "ekcbl", "direct"])
    _add_amp_type(sel)
    _add_sscnet(sel)
    sel.add_argument("--json", action="store_true")

    mot = sub.add_parser("select-motor",
                         help="select motor + amplifier (+ cables) by load")
    mot.add_argument("--torque", type=float, help="load torque in N·m")
    mot.add_argument("--power-kw", type=float,
                     help="load power in kW (with --speed; torque = 9550*kW/rpm)")
    mot.add_argument("--speed", type=float, required=True,
                     help="required speed in r/min")
    mot.add_argument("--inertia", type=float,
                     help="load inertia in kg·m^2 (motor-shaft equivalent)")
    mot.add_argument("--voltage", choices=["200V", "400V"])
    mot.add_argument("--series", choices=["HG-MR", "HG-KR", "HG-SR", "HG-JR"])
    mot.add_argument("--brake", action="store_true")
    mot.add_argument("--distance", type=float,
                     help="cable run in metres; adds the full cable set")
    mot.add_argument("--margin", type=float, default=1.0,
                     help="torque safety margin, e.g. 1.5")
    mot.add_argument("--max", type=int, default=5, dest="max_candidates")
    _add_amp_type(mot, default="B")
    _add_sscnet(mot)
    mot.add_argument("--json", action="store_true")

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
            sscnet_distance_m=args.sscnet_distance,
            axes=args.axes,
            amp_spacing_m=args.amp_spacing,
            amplifier_type=args.amplifier_type,
        )
    elif args.command == "select-motor":
        result = select_motor(
            load_torque_nm=args.torque,
            required_speed_rpm=args.speed,
            load_inertia_kgm2=args.inertia,
            voltage_class=args.voltage,
            series=args.series,
            brake=args.brake,
            distance_m=args.distance,
            torque_margin=args.margin,
            power_kw=args.power_kw,
            max_candidates=args.max_candidates,
            sscnet_distance_m=args.sscnet_distance,
            axes=args.axes,
            amp_spacing_m=args.amp_spacing,
            amplifier_type=args.amplifier_type,
        )
    else:
        result = check_cable_model(args.model)
    return _print(result, args.json)


if __name__ == "__main__":
    sys.exit(main())
