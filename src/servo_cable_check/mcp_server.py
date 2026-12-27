"""Minimal MCP (Model Context Protocol) stdio server, no dependencies.

Lets Codex / Claude Code / other MCP clients call the deterministic
checks instead of guessing part numbers:

    servo-cable-mcp          # or: python -m servo_cable_check.mcp_server

Implements initialize, ping, tools/list and tools/call over
newline-delimited JSON-RPC 2.0 on stdin/stdout.
"""

from __future__ import annotations

import json
import sys

from . import __version__
from .core import check_cable_model, check_selection, select_motor

# All three tools are pure local computation over built-in manual data:
# no writes, no network, same input -> same output.
ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": False,
}

TOOLS = [
    {
        "name": "check_servo_cable_selection",
        "description": (
            "Select and validate Mitsubishi HG-MR/HG-KR/HG-SR/HG-JR servo cables "
            "(encoder, power, brake) for a motor at a given cable distance. "
            "Returns exact part numbers or an error when no such cable exists "
            "(e.g. encoder runs over 50 m). Use this instead of inventing "
            "cable model numbers. With sscnet_distance_m it also selects "
            "the SSCNET III/H fiber chain (controller -> amplifiers). "
            "amplifier_type A = pulse/analogue, B = SSCNET (default), "
            "GF; only variants that exist in the manual are returned. "
            "Scope: HG-MR/KR/SR/JR + MR-J4 only; HG-RR/UR/AK, MR-JE "
            "and MR-J5 are NOT covered and return cannot-be-confirmed."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "motor": {"type": "string", "description": "e.g. HG-KR73BJK, HG-SR1524B"},
                "amplifier": {"type": "string", "description": "e.g. MR-J4-70B (optional)"},
                "distance_m": {"type": "number", "description": "cable run in metres"},
                "brake": {"type": "boolean", "default": False},
                "lead": {"type": "string", "enum": ["A1", "A2"], "default": "A1"},
                "flex": {"type": "string", "enum": ["H", "L"], "default": "H"},
                "encoder_route": {"type": "string", "enum": ["j3ens", "ekcbl", "direct"],
                                  "default": "j3ens"},
                "sscnet_distance_m": {"type": "number",
                                      "description": "controller to first "
                                                     "amplifier in metres; "
                                                     "adds SSCNET III/H "
                                                     "fiber selection "
                                                     "(MR-J3BUS, 50 m max "
                                                     "per segment)"},
                "axes": {"type": "integer",
                         "description": "amplifiers in the SSCNET daisy chain"},
                "amp_spacing_m": {"type": "number", "default": 0.5,
                                  "description": "amplifier-to-amplifier "
                                                 "distance in metres"},
                "amplifier_type": {"type": "string",
                                   "enum": ["A", "B", "GF"],
                                   "default": "B",
                                   "description": "A pulse/analogue, "
                                                  "B SSCNET fibre, GF; "
                                                  "SSCNET fibre needs B"},
            },
            "required": ["motor", "distance_m"],
        },
        "annotations": ANNOTATIONS,
    },
    {
        "name": "check_cable_model",
        "description": (
            "Validate a single Mitsubishi servo cable part number from a BOM "
            "or a generated list, e.g. MR-J3ENSCBL55M-H (which does not exist). "
            "Returns ok=false with the valid lengths when the model is fictitious "
            "or unverified."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "model": {"type": "string", "description": "e.g. MR-PWS1CBL10M-A1-H"},
            },
            "required": ["model"],
        },
        "annotations": ANNOTATIONS,
    },
    {
        "name": "select_servo_motor",
        "description": (
            "Select Mitsubishi HG-series servo motor + MR-J4 amplifier "
            "by load torque (or power) and required speed, ranked "
            "smallest adequate first, with torque utilization, load "
            "inertia ratio against the manual recommendation, and the "
            "full corresponding cable set when distance_m is given, and "
            "SSCNET fiber segments when sscnet_distance_m is given. "
            "amplifier_type A = pulse/analogue, B = SSCNET (default), "
            "GF. Rated torque/speed only; peak torque, duty and "
            "regeneration need a separate check. Scope: HG-MR/KR/SR/JR "
            "+ MR-J4 only; HG-RR/UR/AK, MR-JE and MR-J5 NOT covered. "
            "Use this instead of guessing motor/amplifier combinations."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "load_torque_nm": {"type": "number",
                                   "description": "load torque in N·m"},
                "power_kw": {"type": "number",
                             "description": "alternative to torque: load "
                                            "power in kW (torque = "
                                            "9550*kW/rpm)"},
                "required_speed_rpm": {"type": "number"},
                "load_inertia_kgm2": {"type": "number",
                                      "description": "motor-shaft "
                                                     "equivalent load "
                                                     "inertia"},
                "voltage_class": {"type": "string",
                                  "enum": ["200V", "400V"]},
                "series": {"type": "string",
                           "enum": ["HG-MR", "HG-KR", "HG-SR", "HG-JR"]},
                "brake": {"type": "boolean", "default": False},
                "distance_m": {"type": "number",
                               "description": "cable run in metres; adds "
                                              "the full cable set"},
                "torque_margin": {"type": "number", "default": 1.0},
                "max_candidates": {"type": "integer", "default": 5},
                "sscnet_distance_m": {"type": "number",
                                      "description": "controller to first "
                                                     "amplifier in metres; "
                                                     "adds SSCNET III/H "
                                                     "fiber selection "
                                                     "(MR-J3BUS, 50 m max "
                                                     "per segment)"},
                "axes": {"type": "integer",
                         "description": "amplifiers in the SSCNET daisy chain"},
                "amp_spacing_m": {"type": "number", "default": 0.5,
                                  "description": "amplifier-to-amplifier "
                                                 "distance in metres"},
                "amplifier_type": {"type": "string",
                                   "enum": ["A", "B", "GF"],
                                   "default": "B",
                                   "description": "A pulse/analogue, "
                                                  "B SSCNET fibre, GF; "
                                                  "SSCNET fibre needs B"},
            },
            "required": ["required_speed_rpm"],
        },
        "annotations": ANNOTATIONS,
    },
]


def _call_tool(name: str, arguments: dict) -> dict:
    if name == "check_servo_cable_selection":
        result = check_selection(
            motor=arguments["motor"],
            amplifier=arguments.get("amplifier"),
            distance_m=float(arguments["distance_m"]),
            brake=bool(arguments.get("brake", False)),
            lead=arguments.get("lead", "A1"),
            flex=arguments.get("flex", "H"),
            encoder_route=arguments.get("encoder_route", "j3ens"),
            sscnet_distance_m=arguments.get("sscnet_distance_m"),
            axes=arguments.get("axes"),
            amp_spacing_m=float(arguments.get("amp_spacing_m", 0.5)),
            amplifier_type=arguments.get("amplifier_type"),
        )
    elif name == "select_servo_motor":
        result = select_motor(
            load_torque_nm=arguments.get("load_torque_nm"),
            required_speed_rpm=arguments.get("required_speed_rpm"),
            load_inertia_kgm2=arguments.get("load_inertia_kgm2"),
            voltage_class=arguments.get("voltage_class"),
            series=arguments.get("series"),
            brake=bool(arguments.get("brake", False)),
            distance_m=arguments.get("distance_m"),
            torque_margin=float(arguments.get("torque_margin", 1.0)),
            power_kw=arguments.get("power_kw"),
            max_candidates=int(arguments.get("max_candidates", 5)),
            sscnet_distance_m=arguments.get("sscnet_distance_m"),
            axes=arguments.get("axes"),
            amp_spacing_m=float(arguments.get("amp_spacing_m", 0.5)),
            amplifier_type=arguments.get("amplifier_type", "B"),
        )
    elif name == "check_cable_model":
        result = check_cable_model(arguments["model"])
    else:
        raise ValueError(f"unknown tool: {name}")
    return {
        "content": [{"type": "text",
                     "text": json.dumps(result.to_dict(), ensure_ascii=False, indent=2)}],
        "isError": not result.ok,
    }


def handle(request: dict) -> dict | None:
    method = request.get("method", "")
    req_id = request.get("id")
    params = request.get("params") or {}

    if method.startswith("notifications/"):
        return None
    if method == "initialize":
        result = {
            "protocolVersion": params.get("protocolVersion", "2024-11-05"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "servo-cable-check", "version": __version__},
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        try:
            result = _call_tool(params.get("name", ""), params.get("arguments") or {})
        except Exception as exc:  # surface as tool error, keep server alive
            result = {"content": [{"type": "text", "text": f"error: {exc}"}],
                      "isError": True}
    else:
        return {"jsonrpc": "2.0", "id": req_id,
                "error": {"code": -32601, "message": f"method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            continue
        response = handle(request)
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
