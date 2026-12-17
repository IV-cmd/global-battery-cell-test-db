from pathlib import Path

import numpy as np
from scipy.io import loadmat

from cellbase.model import Batch, Cycle

VERSION = "1"
LAB, CHEMISTRY, RATED_AH = "NASA Ames", "LCO", 2.0


def read(path):
    """One NASA .mat file -> one Batch with a row per discharge cycle."""
    stem = Path(path).stem
    try:
        raw = loadmat(path, squeeze_me=True, struct_as_record=False)[stem].cycle
        discharges = [c.data for c in np.atleast_1d(raw) if c.type == "discharge"]
        cycles = [Cycle(n, {"capacity": (float(d.Capacity), "Ah"),
                            "temperature": (float(np.mean(d.Temperature_measured)), "C")})
                  for n, d in enumerate(discharges, start=1)]
    except (KeyError, AttributeError) as e:
        raise ValueError(f"{path}: not a NASA battery file ({e!r})") from e
    return Batch(lab=LAB, cell=stem, chemistry=CHEMISTRY, protocol="room temperature",
                 rated_capacity_ah=RATED_AH, cycles=cycles)
