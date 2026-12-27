# servo-cable-check

**Deterministic Mitsubishi HG-series servo selection and cable checks —
so you never order a part number that does not exist.**

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python >=3.10](https://img.shields.io/badge/python-%3E%3D3.10-blue.svg)](pyproject.toml)
[![GitHub release](https://img.shields.io/github/v/release/runsenchen06-dotcom/servo-cable-check)](https://github.com/runsenchen06-dotcom/servo-cable-check/releases)
[![tests](https://github.com/runsenchen06-dotcom/servo-cable-check/actions/workflows/tests.yml/badge.svg)](https://github.com/runsenchen06-dotcom/servo-cable-check/actions/workflows/tests.yml)
[![Web calculator](https://img.shields.io/badge/web%20calculator-live-brightgreen.svg)](https://runsenchen06-dotcom.github.io/servo-cable-check/)
[![M8ven Score](https://m8ven.ai/badge/mcp/runsenchen06-dotcom/servo-cable-check)](https://m8ven.ai/mcp/runsenchen06-dotcom/servo-cable-check?s=readme)

**English** | [中文](README.zh.md) | [日本語](README.ja.md)

Web calculator (no install, runs entirely in your browser):
[中文](https://runsenchen06-dotcom.github.io/servo-cable-check/) ·
[English](https://runsenchen06-dotcom.github.io/servo-cable-check/?lang=en) ·
[日本語](https://runsenchen06-dotcom.github.io/servo-cable-check/?lang=ja)

<img src="assets/screenshot.png" alt="Web calculator: motor selection with cable set" width="640">

> Real-world origin: a selection spreadsheet once listed
> `MR-J3ENSCBL55M-H`, `65M` and `70M` encoder cables. None of them
> exist — the manual options stop at 50 m. This tool encodes the manual's ratings, combinations and
> cable rules as code, and refuses to guess outside its scope.

## What it does

1. **Select motor + amplifier** by load torque (or power) and required
   speed: ranked candidates, smallest adequate first, with torque
   utilization, load inertia ratio against the manual's
   recommendation, and the full corresponding cable set for your
   cable distance.
2. **Don't know your torque?** (web calculator) Enter only the load:
   mass, ball-screw lead or pulley diameter, travel speed, horizontal
   or vertical. It estimates torque, load inertia and motor speed
   (constant-speed estimate, margin 1.5 by default, assumptions shown
   on screen) and selects from there.
3. **Select / check cables** for a motor at a given distance: encoder
   cable (plus the 0.3 m motor-side short cable HG-MR/HG-KR require),
   power cable or connector kit, brake cable or kit, and verified
   accessories (encoder connector kits, absolute-position battery) —
   or a clear error when no such finished cable exists (encoder run
   over 50 m, finished MR/KR power/brake over 10 m). The motor picker
   is searchable with series/voltage filters — no scrolling through
   78 models one by one.
4. **Check one part number** from a BOM or a supplier list:
   `MR-J3ENSCBL55M-H` → *does not exist, only 2/5/10/20/30/40/50 m*.
5. **One-click order list** (web calculator): copy motor + amplifier +
   full cable set as plain text and paste it to purchasing or your
   supplier. Amplifier control type is switchable: B type (SSCNET
   fiber, Mitsubishi motion controller) or A type (pulse/analog);
   the result and order list show the type you picked.
   Give the controller-to-amplifier distance and axis count and the
   SSCNET fiber segments (MR-J3BUS, 50 m max per segment) are selected
   too.
6. **MCP server** so Codex / Claude Code / other MCP clients call the
   selection and checks instead of guessing models.
7. **Web calculator** in Chinese / English / Japanese, no install:
   <https://runsenchen06-dotcom.github.io/servo-cable-check/>
   (source: `web/index.html`, no build step, no tracking, inputs never
   leave your device). Mobile view: [assets/screenshot-mobile.png](assets/screenshot-mobile.png).

## Scope (v0.5.0)

Included:

- All 78 motors: HG-MR (5), HG-KR (5), HG-SR (20, 200 V and 400 V),
  HG-JR (48, 1000/1500/3000 r/min, 200 V and 400 V).
- MR-J4 amplifiers: A type (pulse/analogue), B type (SSCNET fibre)
  and GF type of the same capacity, incl. 100 V A1/B1 (small
  HG-MR/KR only), 400 V B4/GF4 and DU drive units. GF has no DU or
  400 V 70 variant. Pick A or B in the web calculator, CLI
  (`--amplifier-type`) or MCP (`amplifier_type`); the result and
  order list show that type, and SSCNET fibre is B-type only.
- Encoder/power/brake cables, connector kits and SSCNET fibre.
  Ratings, recommended amplifier, recommended load inertia ratio and
  cable groups are manual-verified; see
  [docs/data-sources.md](docs/data-sources.md).

NOT included:

- HG-RR / HG-UR / HG-AK motors.
- MR-JE amplifiers and MR-J5 amplifiers.
- The battery set `MR-BAT6V1SET` (not listed in this manual; only
  `MR-BAT6V1BJ` is verified).

Selection uses rated torque (continuous) and rated speed only. Peak
torque, duty cycle and regenerative energy still need checking
against the real motion profile. Anything outside scope returns
"cannot be confirmed", never a guess.

## Install

Not on PyPI yet. Install from GitHub or from a clone:

```bash
pip install git+https://github.com/runsenchen06-dotcom/servo-cable-check.git
# or:
git clone https://github.com/runsenchen06-dotcom/servo-cable-check.git
cd servo-cable-check && pip install .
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

## FAQ

**Why do encoder cables stop at 50 m?**
50 m is the longest option in the manual (`MR-J3ENSCBL□M-H`:
2/5/10/20/30/40/50 m). A longer run is out of specification even if
someone can physically make the cable. Shorten the run or move the
amplifier closer; within the limit you can also self-fabricate with
the encoder connector kits.

**Why are finished HG-MR/HG-KR power and brake cables only 2/5/10 m?**
That is all the manual lists (`MR-PWS1CBL`, `MR-BKS1CBL`). For longer
runs, self-fabricate the cable (mind wire gauge and voltage drop)
using the relay stub cables / connector kits — the tool flags this
instead of inventing a 20 m finished cable.

**MR-J4-B or MR-J4-A?**
B is the SSCNET III/H fiber-network type and needs a Mitsubishi
motion controller. If your controller outputs pulse train or analog
command, order the same-capacity A type (`MR-J4-□A`). The tool shows
the standard B combination and reminds you of this in every result.

**What does "cannot be confirmed" mean?**
The model is outside the manual-verified scope of this tool. It may
or may not exist — the tool refuses to guess. A known family with an
invalid length is reported differently: "does not exist", with the
valid lengths listed.

**Does selection check peak torque?**
No. It checks rated (continuous) torque and rated speed, plus load
inertia ratio when you provide inertia. Peak torque, duty cycle,
regenerative energy and gravity (unbalanced) torque still need a
calculation against your real motion profile.

**What about the battery `MR-BAT6V1SET`?**
It is not listed in the HG manual this tool is built from — only
`MR-BAT6V1BJ` (plus relay cable `MR-BT6VCBL03M`) is verified there,
so the set reports "cannot be confirmed". Check the current official
manual before ordering it.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Disclaimer

Independent open-source tool, not affiliated with Mitsubishi Electric.
Always confirm selections against the current official manual before
ordering or wiring. MIT licensed.
