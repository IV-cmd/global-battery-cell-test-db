import math
from dataclasses import dataclass

from cellbase.units import UnitError, to_canonical


@dataclass
class Reject:
    row_ref: str
    reason: str
    detail: str = ""


def _convert(ref, name, value, unit, quantities):
    if name not in quantities:
        return None, Reject(ref, "unknown_quantity", name)
    canonical, lo, hi = quantities[name]
    try:
        v = to_canonical(value, unit, canonical)
    except UnitError as e:
        return None, Reject(ref, "bad_unit", str(e))
    if not math.isfinite(v):
        return None, Reject(ref, "not_finite", repr(value))
    if not lo <= v <= hi:
        return None, Reject(ref, "out_of_range", f"{v} {canonical} not in [{lo}, {hi}]")
    return v, None


def validate(cycles, quantities):
    """quantities: {name: (canonical unit, min, max)}.

    Returns (good, rejects). good is [(cycle_no, {name: (value, orig_unit)})]
    with values already in canonical units.
    """
    good, rejects, last = [], [], -1
    for c in cycles:
        if c.cycle_no <= last:
            rejects.append(Reject(f"cycle {c.cycle_no}", "cycle_order", f"after cycle {last}"))
            continue
        last = c.cycle_no
        values = {}
        for name, (value, unit) in c.values.items():
            v, reject = _convert(f"cycle {c.cycle_no} {name}", name, value, unit, quantities)
            if reject:
                rejects.append(reject)
            else:
                values[name] = (v, unit)
        if values:
            good.append((c.cycle_no, values))
    return good, rejects
