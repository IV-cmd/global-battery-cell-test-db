import pandas as pd

DIP = 0.6        # under 60% of the lower neighbour: a cut-in-two cycle or a bad reading
OVER_RATED = 1.5  # more than 1.5x the rated capacity


def suspect(df):
    """Rows of capacity() that look wrong, with a reason. Flags only, never fixes."""
    found = [df.iloc[:0].assign(reason="")]
    for _, g in df.groupby(["lab", "cell"]):
        g = g.sort_values("cycle_no")
        cap = g["capacity_ah"]
        lower_neighbour = pd.concat([cap.shift(), cap.shift(-1)], axis=1).min(axis=1, skipna=False)
        masks = {
            "gap": g["cycle_no"].diff() > 1,
            "dip": cap < DIP * lower_neighbour,
            "over_rated": cap > OVER_RATED * g["rated_ah"],
        }
        found += [g[mask].assign(reason=reason) for reason, mask in masks.items()]
    return pd.concat(found, ignore_index=True).sort_values(["lab", "cell", "cycle_no"], ignore_index=True)
