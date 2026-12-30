"""REV 008342 Tri-State code generation.

Confirmed encoding (verified against graznik.de "Teil 4", rc-switch
getCodeWordD, and a physical switch test on 2026-12-30):

    code word = group(4) + device(3) + "000" + state(2)   == 12 tri-state chars

    group:  A=1FFF  B=F1FF  C=FF1F  D=FFF1
    device: 1=1FF   2=F1F   3=FF1
    state:  ON="10"  OFF="01"

The CUL transmits '0' as short/long, '1' as long/short, 'F' as
short/long + long/short (float), base pulse 350 us.
"""

from __future__ import annotations

GROUPS = "ABCD"
GROUP_CODES = {
    "A": "1FFF",
    "B": "F1FF",
    "C": "FF1F",
    "D": "FFF1",
}
DEVICE_CODES = {
    1: "1FF",
    2: "F1F",
    3: "FF1",
}
ON = "10"
OFF = "01"


def rev_code(group: str, device: int, on: bool) -> str:
    """Return the 12-char tri-state code word for REV 008342.

    group: 'A'..'D'
    device: 1..3
    on: True -> ON, False -> OFF
    """
    g = group.upper()
    if g not in GROUP_CODES:
        raise ValueError(f"invalid group {group!r} (must be A-D)")
    if device not in DEVICE_CODES:
        raise ValueError(f"invalid device {device!r} (must be 1-3)")

    state = ON if on else OFF
    return GROUP_CODES[g] + DEVICE_CODES[device] + "000" + state


def rev_command(group: str, device: int, on: bool) -> str:
    """Return the full CUL 'is' command (without trailing newline)."""
    return "is" + rev_code(group, device, on)


# ---------------------------------------------------------------------------
# Alternative encodings (documented fallbacks, not confirmed for 008342)
# ---------------------------------------------------------------------------

def rev_code_variant_b(group: str, device: int, on: bool) -> str:
    """FHEM 'REV Telecontrol' variant B (different tail).

    A2 ON  -> 1FFFF1F0FFFF
    A2 OFF -> 1FFFF1F0FF00
    """
    g = GROUP_CODES[group.upper()]
    d = DEVICE_CODES[device]
    tail = "FFFF" if on else "FF00"
    return g + d + "0" + tail
