import pandas as pd

WINDOW = 11       # cycles in the rolling median; needs at least half of them to judge a cycle
DIP = 0.9         # under 90% of the rolling median (normal cycles sit within 2% of it)
OVER_RATED = 1.5  # more than 1.5x the rated capacity


def suspect(df):
    """Rows of capacity() that look wrong, with a reason. Flags only, never fixes."""
    found = [df.iloc[:0].assign(reason="")]
    for _, g in df.groupby(["lab", "cell"]):
        g = g.sort_values("cycle_no")
        cap = g["capacity_ah"]
        median = cap.rolling(WINDOW, center=True, min_periods=WINDOW // 2 + 1).median()
        masks = {
            "gap": g["cycle_no"].diff() > 1,
            "dip": cap < DIP * median,
            "over_rated": cap > OVER_RATED * g["rated_ah"],
        }
        found += [g[mask].assign(reason=reason) for reason, mask in masks.items()]
    return pd.concat(found, ignore_index=True).sort_values(["lab", "cell", "cycle_no"], ignore_index=True)
