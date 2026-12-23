"""Deterministic checks for Mitsubishi HG-series servo cable selections.

Scope of v0.1 (deliberately narrow, every rule traceable to a manual page):
  * Amplifier combinations verified for HG-KR43, HG-KR73, HG-SR1024,
    HG-SR1524 (HG-series technical manual, combination tables).
  * Cable rules at series level for HG-KR / HG-MR / HG-SR from chapter 5
    (wiring options) of the same manual. Printed page numbers are cited
    in docs/data-sources.md.

Anything outside this scope returns "unknown / not in database" instead
of guessing. That is the point of the tool: part numbers must not be
hallucinated.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# --- Verified data -------------------------------------------------------

# motor base model -> (series, recommended amplifier base, voltage class)
KNOWN_MOTORS = {
    "HG-KR43": ("HG-KR", "MR-J4-40B", "200V"),
    "HG-KR73": ("HG-KR", "MR-J4-70B", "200V"),
    "HG-SR1024": ("HG-SR", "MR-J4-100B4", "400V"),
    "HG-SR1524": ("HG-SR", "MR-J4-200B4", "400V"),
}

# Encoder cable MR-J3ENSCBL□M-_  (manual printed p.5-19)
J3ENS_LENGTHS = {"L": [2, 5, 10, 20, 30], "H": [2, 5, 10, 20, 30, 40, 50]}
# Encoder cable MR-EKCBL□M-_  (p.5-13); 30/40/50 m are 4-wire type
EKCBL_LENGTHS = {"L": [20, 30], "H": [20, 30, 40, 50]}
EKCBL_4WIRE_LENGTHS = {30, 40, 50}
# Motor power / brake cables for HG-MR & HG-KR (p.5-28 / p.5-31)
PWS1_LENGTHS = [2, 5, 10]
BKS1_LENGTHS = [2, 5, 10]
# SR power connector kit MR-PWCNS4 verified for these motors (p.5-7)
PWCNS4_MOTORS = {"HG-SR1024", "HG-SR1524"}

ENCODER_MAX_M = 50


@dataclass
class Result:
    ok: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    items: list[dict] = field(default_factory=list)  # {role, model, note}
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "errors": self.errors,
            "warnings": self.warnings,
            "items": self.items,
            "notes": self.notes,
        }


def _motor_base(motor: str) -> str:
    """HG-KR43BJK -> HG-KR43 ; HG-SR1524B -> HG-SR1524."""
    m = motor.strip().upper()
    for base in KNOWN_MOTORS:
        if m.startswith(base):
            return base
    return m


def _series(motor: str) -> str | None:
    m = motor.strip().upper()
    for s in ("HG-KR", "HG-MR", "HG-SR"):
        if m.startswith(s):
            return s
    return None


def _amplifier_base(amp: str) -> str:
    """MR-J4-40B-RJ010 -> MR-J4-40B (variant suffixes not checked in v0.1)."""
    a = amp.strip().upper()
    a = re.sub(r"-(RJ010|RJ020|RJ|GF)$", "", a)
    return a


def _pick(lengths: list[int], distance: float) -> int | None:
    for length in lengths:
        if length >= distance:
            return length
    return None


def check_selection(
    motor: str,
    amplifier: str | None = None,
    distance_m: float = 5,
    brake: bool = False,
    lead: str = "A1",          # A1 load-side, A2 opposite-load-side (KR/MR)
    flex: str = "H",           # H high-flex-life, L standard
    encoder_route: str = "j3ens",  # "j3ens" or "ekcbl" (KR/MR only)
) -> Result:
    r = Result(ok=True)
    base = _motor_base(motor)
    series = _series(motor)
    lead = lead.upper()
    flex = flex.upper()

    if series is None:
        r.ok = False
        r.errors.append(
            f"Motor {motor!r} is outside v0.1 scope (HG-KR / HG-MR / HG-SR only). "
            "No selection was generated rather than guessing."
        )
        return r
    if lead not in ("A1", "A2"):
        r.ok = False
        r.errors.append("lead must be A1 (load-side) or A2 (opposite-load-side).")
        return r
    if flex not in ("H", "L"):
        r.ok = False
        r.errors.append("flex must be H (high flex life) or L (standard).")
        return r
    if distance_m <= 0:
        r.ok = False
        r.errors.append("distance_m must be positive.")
        return r

    # Amplifier combination (only where verified)
    if base in KNOWN_MOTORS:
        _, recommended, voltage = KNOWN_MOTORS[base]
        r.notes.append(f"{base}: {voltage} class, recommended amplifier {recommended}.")
        if amplifier:
            if _amplifier_base(amplifier) == recommended:
                r.notes.append(f"Amplifier {amplifier} matches the verified combination.")
                if amplifier.strip().upper() != recommended:
                    r.warnings.append(
                        "Amplifier variant suffix (-RJ/-GF/...) was not checked in v0.1; "
                        "confirm the variant against the manual."
                    )
            else:
                r.ok = False
                r.errors.append(
                    f"Amplifier {amplifier} does not match {base}; "
                    f"verified combination is {recommended}."
                )
    elif amplifier:
        r.warnings.append(
            f"Amplifier combination for {motor} is not in the v0.1 database; "
            "cable rules below are series-level only. Verify the pairing in the manual."
        )

    # Encoder cable
    if distance_m > ENCODER_MAX_M:
        r.ok = False
        r.errors.append(
            f"Distance {distance_m:g} m exceeds the {ENCODER_MAX_M} m encoder-cable limit. "
            "No such finished encoder cable exists in the manual (e.g. a 55M/65M/70M "
            "model would be fictitious). Move the amplifier closer, or put the amplifier "
            "in a remote cabinet and run SSCNET fibre (single segment also max 50 m, "
            "daisy-chain for longer runs)."
        )
        return r

    if encoder_route == "ekcbl":
        if series == "HG-SR":
            r.ok = False
            r.errors.append("MR-EKCBL route is for HG-MR/HG-KR only, not HG-SR.")
            return r
        length = _pick(EKCBL_LENGTHS[flex], distance_m)
        if length is None:
            r.ok = False
            r.errors.append(
                f"No MR-EKCBL-{flex} length covers {distance_m:g} m "
                f"(available: {EKCBL_LENGTHS[flex]}). Use the MR-J3ENSCBL route."
            )
            return r
        r.items.append({
            "role": "encoder cable (amplifier side)",
            "model": f"MR-EKCBL{length}M-{flex}",
            "note": "IP20",
        })
        r.items.append({
            "role": "encoder cable (motor side, 0.3 m)",
            "model": f"MR-J3JCBL03M-{lead}-L",
            "note": "required with MR-EKCBL",
        })
        if length in EKCBL_4WIRE_LENGTHS:
            r.warnings.append(
                "This length is 4-wire type: set the amplifier parameter for 4-wire "
                "encoder ([Pr. PC04] on MR-J4-B) or it will alarm AL.16."
            )
    elif encoder_route == "j3ens":
        length = _pick(J3ENS_LENGTHS[flex], distance_m)
        if length is None:
            r.ok = False
            r.errors.append(
                f"No MR-J3ENSCBL-{flex} length covers {distance_m:g} m "
                f"(available: {J3ENS_LENGTHS[flex]}). "
                + ("The -L type stops at 30 m; use -H for 40/50 m." if flex == "L" else "")
            )
            return r
        r.items.append({
            "role": "encoder cable",
            "model": f"MR-J3ENSCBL{length}M-{flex}",
            "note": "IP67, 2-wire type",
        })
        if series in ("HG-KR", "HG-MR"):
            r.items.append({
                "role": "encoder cable (motor side, 0.3 m)",
                "model": f"MR-J3JSCBL03M-{lead}-L",
                "note": "required for HG-KR/HG-MR with MR-J3ENSCBL",
            })
    else:
        r.ok = False
        r.errors.append("encoder_route must be 'j3ens' or 'ekcbl'.")
        return r

    # Power and brake
    if series in ("HG-KR", "HG-MR"):
        length = _pick(PWS1_LENGTHS, distance_m)
        if length is not None:
            r.items.append({
                "role": "motor power cable",
                "model": f"MR-PWS1CBL{length}M-{lead}-{flex}",
                "note": "IP65",
            })
            if brake:
                r.items.append({
                    "role": "brake cable",
                    "model": f"MR-BKS1CBL{length}M-{lead}-{flex}",
                    "note": "IP65",
                })
        else:
            r.warnings.append(
                f"Finished power/brake cables for {series} only go up to 10 m "
                f"(2/5/10 m). At {distance_m:g} m they must be self-fabricated with "
                "the connector kits in the manual; do not order a longer "
                "MR-PWS1CBL/MR-BKS1CBL model - it does not exist. Also check "
                "voltage drop on long runs."
            )
            r.items.append({
                "role": "motor power cable",
                "model": "self-fabricated (connector kit per manual ch.5)",
                "note": "no finished model over 10 m",
            })
            if brake:
                r.items.append({
                    "role": "brake cable",
                    "model": "self-fabricated (connector kit per manual ch.5)",
                    "note": "no finished model over 10 m",
                })
    else:  # HG-SR
        if base in PWCNS4_MOTORS:
            r.items.append({
                "role": "motor power cable",
                "model": "self-fabricated + MR-PWCNS4 connector kit",
                "note": "wire 2-3.5 mm2 (AWG14-12); brake is in the same connector, "
                        "no separate brake cable",
            })
        else:
            r.warnings.append(
                "HG-SR power cables are self-fabricated with a connector kit; "
                "the exact kit for this motor is not in the v0.1 database "
                "(MR-PWCNS4 is verified only for HG-SR1024/HG-SR1524). "
                "Check manual ch.5 before ordering."
            )
            r.items.append({
                "role": "motor power cable",
                "model": "self-fabricated (connector kit per manual ch.5)",
                "note": "kit not verified for this motor in v0.1",
            })

    return r


# --- Single part-number validation (BOM line check) ----------------------

_PATTERNS = [
    ("MR-J3ENSCBL", re.compile(r"^MR-J3ENSCBL(\d+)M-([LH])$"), J3ENS_LENGTHS),
    ("MR-EKCBL", re.compile(r"^MR-EKCBL(\d+)M-([LH])$"), EKCBL_LENGTHS),
    ("MR-PWS1CBL", re.compile(r"^MR-PWS1CBL(\d+)M-A[12]-([LH])$"),
     {"L": PWS1_LENGTHS, "H": PWS1_LENGTHS}),
    ("MR-BKS1CBL", re.compile(r"^MR-BKS1CBL(\d+)M-A[12]-([LH])$"),
     {"L": BKS1_LENGTHS, "H": BKS1_LENGTHS}),
]

_EXACT_KNOWN = {
    "MR-J3JSCBL03M-A1-L": "motor-side encoder short cable 0.3 m, load-side (HG-KR/HG-MR, with MR-J3ENSCBL)",
    "MR-J3JSCBL03M-A2-L": "motor-side encoder short cable 0.3 m, opposite-load-side (HG-KR/HG-MR, with MR-J3ENSCBL)",
    "MR-J3JCBL03M-A1-L": "motor-side encoder short cable 0.3 m, load-side (HG-KR/HG-MR, with MR-EKCBL)",
    "MR-J3JCBL03M-A2-L": "motor-side encoder short cable 0.3 m, opposite-load-side (HG-KR/HG-MR, with MR-EKCBL)",
    "MR-PWCNS4": "power connector kit, verified for HG-SR1024/HG-SR1524 (wire 2-3.5 mm2)",
    "MR-PWCNS5": "power connector kit for larger HG-SR models (wire 5.5-8 mm2); check motor applicability in manual",
    "MR-ECNM": "encoder connector kit for self-fabricated encoder cables",
}


def check_cable_model(model: str) -> Result:
    """Validate one cable part number, e.g. from a BOM or an AI-generated list."""
    r = Result(ok=True)
    m = model.strip().upper()

    if m in _EXACT_KNOWN:
        r.items.append({"role": "cable/kit", "model": m, "note": _EXACT_KNOWN[m]})
        return r

    for family, pattern, lengths_by_flex in _PATTERNS:
        match = pattern.match(m)
        if match:
            length, flex = int(match.group(1)), match.group(2)
            valid = lengths_by_flex[flex]
            if length in valid:
                r.items.append({
                    "role": "cable",
                    "model": m,
                    "note": f"{family} {length} m, {'high-flex' if flex == 'H' else 'standard'} type",
                })
                if family == "MR-EKCBL" and length in EKCBL_4WIRE_LENGTHS:
                    r.warnings.append(
                        "4-wire type: set the amplifier 4-wire encoder parameter "
                        "([Pr. PC04] on MR-J4-B) or it will alarm AL.16."
                    )
            else:
                r.ok = False
                r.errors.append(
                    f"{m} does not exist: {family}-{flex} is only made in "
                    f"{'/'.join(str(x) for x in valid)} m."
                )
            return r

    r.ok = False
    r.errors.append(
        f"{m} is not in the v0.1 database, so its existence cannot be confirmed. "
        "Treat it as unverified (a common failure mode is an AI-invented model) "
        "and check it against the manual before ordering."
    )
    return r
