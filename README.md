# servo-cable-check

**Deterministic Mitsubishi HG-series servo selection and cable checks —
so neither you nor your AI invents a part number that does not exist.**

三菱 HG 系列伺服选型与电缆校验器：按负载选电机+放大器+对应线缆，
或校验已有选型，专治不存在的型号（比如 55 米编码器线）。

> Real-world origin: a selection spreadsheet once listed
> `MR-J3ENSCBL55M-H`, `65M` and `70M` encoder cables. None of them
> exist - the manual options stop at 50 m. AI assistants make the same
> mistake. This tool encodes the manual's ratings, combinations and
> cable rules as code, and refuses to guess outside its scope.

## What it does

1. **Select motor + amplifier （选型）** by load torque (or power) and
   required speed: ranked candidates, smallest adequate first, with
   torque utilization, load inertia ratio against the manual's
   recommendation, and the full corresponding cable set for your
   cable distance.
2. **Select / check cables** for a motor at a given distance: encoder
   cable (plus the 0.3 m motor-side short cable HG-MR/HG-KR require),
   power cable or connector kit, brake cable or kit, and verified
   accessories (encoder connector kits, absolute-position battery) -
   or a clear error when no such finished cable exists (encoder run
   over 50 m, finished MR/KR power/brake over 10 m).
3. **Check one part number** from a BOM or an AI-generated list:
   `MR-J3ENSCBL55M-H` → *does not exist, only 2/5/10/20/30/40/50 m*.
4. **MCP server** so Codex / Claude Code / other MCP clients call the
   selection and checks instead of hallucinating models.
5. **Web calculator** for quick checks, no install:
   <https://runsenchen06-dotcom.github.io/servo-cable-check/>
   (source: `web/index.html`, no build step).

## Scope (v0.2)

- All 78 motors in the HG manual: HG-MR (5), HG-KR (5), HG-SR (20,
  200 V and 400 V), HG-JR (48, 1000/1500/3000 r/min, 200 V and 400 V).
  Ratings, recommended MR-J4 amplifier (standard combination; A/B/GF
  types of the same capacity accepted), recommended load inertia
  ratio, and cable groups are manual-verified; see
  [docs/data-sources.md](docs/data-sources.md).
- Selection uses rated torque (continuous) and rated speed. Peak
  torque, duty cycle and regenerative energy still need checking
  against the real motion profile.
- Anything outside scope returns "cannot be confirmed", never a guess.

## Install

```bash
pip install servo-cable-check   # once published to PyPI
# or from source:
pip install .
```

## CLI

```bash
# Select motor + amplifier + cables by load
servo-cable-check select-motor --torque 2 --speed 3000 --voltage 200V \
    --brake --distance 8 --inertia 0.001
#   HG-JR73B + MR-J4-70B (200V, 750 W, 2.4 N·m @ 3000 r/min, ...)
#     encoder cable: MR-J3ENSCBL10M-H  (IP67)
#     motor power cable: self-fabricated + MR-PWCNS4 connector kit ...

# Or by power: torque [N·m] = 9550 x power [kW] / speed [r/min]
servo-cable-check select-motor --power-kw 0.75 --speed 3000 --series HG-KR

# Check cables for a known motor
servo-cable-check select --motor HG-KR73BJK --amplifier MR-J4-70B \
    --distance 48 --brake
#   encoder cable: MR-J3ENSCBL50M-H  (IP67)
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

Tools: `check_servo_cable_selection`, `check_cable_model`,
`select_servo_motor`.

## Python API

```python
from servo_cable_check import check_selection, check_cable_model, select_motor

r = select_motor(load_torque_nm=7.0, required_speed_rpm=2000,
                 voltage_class="400V", brake=True, distance_m=30)
print(r.candidates[0]["motor"], r.candidates[0]["amplifier"])
# HG-SR1524B MR-J4-200B4, with cables in r.candidates[0]["cables"]

r = check_selection("HG-SR1524B", "MR-J4-200B4", distance_m=50, brake=True)
assert r.ok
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
