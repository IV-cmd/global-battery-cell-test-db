import pandas as pd

from cellbase.checks import suspect


def healthy(n=15):
    return [round(1.1 - 0.01 * i, 3) for i in range(n)]


def frame(caps, cycles=None, rated=1.1, cell="c1", lab="L"):
    cycles = cycles or list(range(1, len(caps) + 1))
    return pd.DataFrame({"lab": lab, "cell": cell, "rated_ah": rated,
                         "cycle_no": cycles, "capacity_ah": caps})


def reasons(df):
    return list(zip(df["cycle_no"], df["reason"]))


def with_value(caps, at, value):
    caps = list(caps)
    caps[at] = value
    return caps


def test_healthy_cell_has_nothing_flagged():
    assert suspect(frame(healthy())).empty


def test_a_steady_fall_is_not_a_dip():
    assert suspect(frame([round(1.1 - 0.01 * i, 3) for i in range(20)])).empty


def test_one_cycle_far_below_its_surroundings_is_a_dip():
    assert reasons(suspect(frame(with_value(healthy(), 7, 0.3)))) == [(8, "dip")]


def test_two_low_cycles_in_a_row_are_both_flagged():
    caps = with_value(with_value(healthy(), 7, 0.3), 8, 0.35)
    assert reasons(suspect(frame(caps))) == [(8, "dip"), (9, "dip")]


def test_a_small_wobble_is_not_a_dip():
    assert suspect(frame(with_value(healthy(), 7, 0.95 * healthy()[7]))).empty


def test_missing_cycle_numbers_are_flagged_on_the_cycle_after_the_gap():
    cycles = [1, 2, 3, 4, 5, 6, 9, 10]
    assert reasons(suspect(frame(healthy(8), cycles=cycles))) == [(9, "gap")]


def test_capacity_over_the_rating_is_flagged():
    assert reasons(suspect(frame(with_value(healthy(), 7, 2.4)))) == [(8, "over_rated")]


def test_too_few_cycles_to_judge_a_dip():
    assert suspect(frame([1.1, 0.1, 1.0])).empty


def test_cell_without_a_rating_skips_the_rating_check():
    assert suspect(frame([5.0, 5.0], rated=float("nan"))).empty


def test_each_cell_is_checked_on_its_own_and_empty_input_is_fine():
    both = pd.concat([frame(healthy(), cell="a"), frame(with_value(healthy(), 7, 0.2), cell="b")])
    assert reasons(suspect(both)) == [(8, "dip")]
    assert suspect(frame([])).empty
