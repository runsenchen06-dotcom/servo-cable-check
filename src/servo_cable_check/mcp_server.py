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
from .core import check_cable_model, check_selection

TOOLS = [
    {
        "name": "check_servo_cable_selection",
        "description": (
            "Select and validate Mitsubishi HG-KR/HG-MR/HG-SR servo cables "
            "(encoder, power, brake) for a motor at a given cable distance. "
            "Returns exact part numbers or an error when no such cable exists "
            "(e.g. encoder runs over 50 m). Use this instead of inventing "
            "cable model numbers."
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
                "encoder_route": {"type": "string", "enum": ["j3ens", "ekcbl"],
                                  "default": "j3ens"},
            },
            "required": ["motor", "distance_m"],
        },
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
