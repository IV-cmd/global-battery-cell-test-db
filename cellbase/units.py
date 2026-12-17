class UnitError(ValueError):
    pass


# unit -> (canonical unit, scale, offset); canonical = value * scale + offset
UNITS = {
    "Ah": ("Ah", 1, 0), "mAh": ("Ah", 1e-3, 0),
    "Wh": ("Wh", 1, 0), "mWh": ("Wh", 1e-3, 0), "kWh": ("Wh", 1e3, 0),
    "V": ("V", 1, 0), "mV": ("V", 1e-3, 0),
    "Ohm": ("Ohm", 1, 0), "mOhm": ("Ohm", 1e-3, 0),
    "C": ("C", 1, 0), "K": ("C", 1, -273.15),
}


def to_canonical(value, unit, want):
    """Convert value from unit to the canonical unit `want`."""
    if unit not in UNITS:
        raise UnitError(f"unknown unit {unit!r}")
    canonical, scale, offset = UNITS[unit]
    if canonical != want:
        raise UnitError(f"{unit!r} is not a unit of {want!r}")
    return value * scale + offset
