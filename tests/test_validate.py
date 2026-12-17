import pytest

from cellbase.model import Cycle
from cellbase.validate import validate

Q = {"capacity": ("Ah", 0, 10), "temperature": ("C", -40, 100)}


def reasons(rejects):
    return [r.reason for r in rejects]


def test_good_cycle_is_converted_and_keeps_original_unit():
    good, rejects = validate([Cycle(1, {"capacity": (2000, "mAh")})], Q)
    assert rejects == []
    assert good[0][0] == 1
    assert good[0][1]["capacity"] == (pytest.approx(2.0), "mAh")


@pytest.mark.parametrize("values,reason", [
    ({"capacity": (1, "furlong")}, "bad_unit"),
    ({"capacity": (float("nan"), "Ah")}, "not_finite"),
    ({"capacity": (float("inf"), "Ah")}, "not_finite"),
    ({"capacity": (-1, "Ah")}, "out_of_range"),
    ({"capacity": (500, "Ah")}, "out_of_range"),
    ({"colour": (1, "Ah")}, "unknown_quantity"),
])
def test_bad_measurement_is_rejected_with_reason(values, reason):
    good, rejects = validate([Cycle(1, values)], Q)
    assert good == []
    assert reasons(rejects) == [reason]


def test_one_bad_measurement_keeps_the_rest_of_the_cycle():
    good, rejects = validate([Cycle(1, {"capacity": (1, "Ah"), "temperature": (900, "C")})], Q)
    assert list(good[0][1]) == ["capacity"]
    assert reasons(rejects) == ["out_of_range"]


def test_repeated_or_backwards_cycle_numbers_are_rejected():
    cycles = [Cycle(1, {"capacity": (1, "Ah")}), Cycle(1, {"capacity": (1, "Ah")}),
              Cycle(3, {"capacity": (1, "Ah")}), Cycle(2, {"capacity": (1, "Ah")})]
    good, rejects = validate(cycles, Q)
    assert [n for n, _ in good] == [1, 3]
    assert reasons(rejects) == ["cycle_order", "cycle_order"]
