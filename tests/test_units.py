import pytest

from cellbase.units import UnitError, to_canonical


def test_milliamp_hours_to_amp_hours():
    assert to_canonical(2000, "mAh", "Ah") == pytest.approx(2.0)


def test_kelvin_to_celsius():
    assert to_canonical(300, "K", "C") == pytest.approx(26.85)


def test_unknown_unit():
    with pytest.raises(UnitError):
        to_canonical(1, "furlong", "Ah")


def test_unit_of_the_wrong_kind():
    with pytest.raises(UnitError):
        to_canonical(1, "V", "Ah")
