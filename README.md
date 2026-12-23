# servo-cable-check

**Deterministic checks for Mitsubishi HG-series servo cable selections —
so neither you nor your AI invents a part number that does not exist.**

三菱 HG 系列伺服电缆校验器：编码器线、动力线、抱闸线选型校验，
专治不存在的型号（比如 55 米编码器线）。

> Real-world origin: a selection spreadsheet once listed
> `MR-J3ENSCBL55M-H`, `65M` and `70M` encoder cables. None of them
> exist - the manual options stop at 50 m. AI assistants make the same
> mistake. This tool encodes the manual's length options and
> applicability rules as code, and refuses to guess outside its scope.

## What it does

1. **Select** cables for a motor at a given distance: encoder cable
   (plus the 0.3 m motor-side short cable HG-KR/HG-MR require), power
   cable and brake cable - or a clear error when no such finished
   cable exists (encoder run over 50 m, finished power/brake over 10 m).
2. **Check one part number** from a BOM or an AI-generated list:
   `MR-J3ENSCBL55M-H` → *does not exist, only 2/5/10/20/30/40/50 m*.
3. **MCP server** so Codex / Claude Code / other MCP clients call the
   checks instead of hallucinating models.
4. **Web calculator** for quick checks, no install:
   <https://runsenchen06-dotcom.github.io/servo-cable-check/>
   (source: `web/index.html`, no build step).

## Scope (v0.1, deliberately narrow)

- Amplifier combinations verified: HG-KR43→MR-J4-40B,
  HG-KR73→MR-J4-70B, HG-SR1024→MR-J4-100B4, HG-SR1524→MR-J4-200B4.
- Cable rules at series level for HG-KR / HG-MR / HG-SR, from chapter 5
  of the HG-series technical manual. Every rule is traced in
  [docs/data-sources.md](docs/data-sources.md).
- Anything outside scope returns "cannot be confirmed", never a guess.

## Install

```bash
pip install servo-cable-check   # once published to PyPI
# or from source:
pip install .
```

## CLI

```bash
servo-cable-check select --motor HG-KR73BJK --amplifier MR-J4-70B \
    --distance 48 --brake
#   encoder cable: MR-J3ENSCBL50M-H  (IP67, 2-wire type)
#   encoder cable (motor side, 0.3 m): MR-J3JSCBL03M-A1-L
#   WARNING: Finished power/brake cables ... only go up to 10 m ...

servo-cable-check check-model MR-J3ENSCBL55M-H
#   ERROR: MR-J3ENSCBL55M-H does not exist: MR-J3ENSCBL-H is only made
#          in 2/5/10/20/30/40/50 m.
```

Add `--json` for machine-readable output. Exit code is non-zero when a
selection or model is invalid, so it can gate a BOM in CI.

## MCP server (Codex / Claude Code)

```bash
servo-cable-mcp   # stdio MCP server, no dependencies
```

Codex `config.toml`:

```toml
[mcp_servers.servo-cable-check]
command = "servo-cable-mcp"
```

Tools: `check_servo_cable_selection`, `check_cable_model`.

## Python API

```python
from servo_cable_check import check_selection, check_cable_model

r = check_selection("HG-SR1524B", "MR-J4-200B4", distance_m=50, brake=True)
assert r.ok
print([item["model"] for item in r.items])

assert not check_cable_model("MR-PWS1CBL20M-A1-H").ok  # only 2/5/10 m
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## Disclaimer

Independent open-source tool, not affiliated with Mitsubishi Electric.
Always confirm selections against the current official manual before
ordering or wiring. MIT licensed.
