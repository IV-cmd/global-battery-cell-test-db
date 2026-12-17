import pandas as pd

from cellbase.checks import suspect


def frame(caps, cycles=None, rated=1.1, cell="c1", lab="L"):
    cycles = cycles or list(range(1, len(caps) + 1))
    return pd.DataFrame({"lab": lab, "cell": cell, "rated_ah": rated,
                         "cycle_no": cycles, "capacity_ah": caps})


def reasons(df):
    return list(zip(df["cycle_no"], df["reason"]))


def test_healthy_cell_has_nothing_flagged():
    assert suspect(frame([1.1, 1.05, 1.0, 0.95])).empty


def test_missing_cycle_numbers_are_flagged_on_the_cycle_after_the_gap():
    assert reasons(suspect(frame([1.1, 1.0, 0.9], cycles=[1, 2, 5]))) == [(5, "gap")]


def test_one_cycle_far_below_both_neighbours_is_a_dip():
    assert reasons(suspect(frame([1.1, 1.05, 0.3, 1.0, 0.95]))) == [(3, "dip")]


def test_a_steady_fall_is_not_a_dip():
    assert suspect(frame([1.1, 0.8, 0.5, 0.3])).empty


def test_capacity_over_the_rating_is_flagged():
    assert reasons(suspect(frame([1.1, 2.4, 1.0]))) == [(2, "over_rated")]


def test_cell_without_a_rating_skips_the_rating_check():
    assert suspect(frame([5.0, 5.0], rated=float("nan"))).empty


def test_each_cell_is_checked_on_its_own_and_empty_input_is_fine():
    both = pd.concat([frame([1.1, 1.0], cell="a"), frame([1.0, 0.2, 1.0], cell="b")])
    assert reasons(suspect(both)) == [(2, "dip")]
    assert suspect(frame([])).empty
