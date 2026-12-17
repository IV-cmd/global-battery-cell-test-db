from dataclasses import dataclass, field


@dataclass
class Cycle:
    cycle_no: int
    values: dict  # quantity name -> (value, unit as the lab wrote it)


@dataclass
class Batch:
    """What an importer hands over: one cell, one protocol, its cycles."""
    lab: str
    cell: str
    chemistry: str
    protocol: str
    cycles: list = field(default_factory=list)
    country: str | None = None
    maker: str | None = None
    rated_capacity_ah: float | None = None
    charge_c_rate: float | None = None
    discharge_c_rate: float | None = None
    temp_c: float | None = None
