"""Draw the README figures from the database: CELLBASE_DSN=... python docs/figures.py"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from cellbase import client
from cellbase.checks import DIP, WINDOW, suspect
from cellbase.db import connect

OUT = "docs/img/"
df = client.capacity(connect())
flagged = suspect(df)
bad = flagged[["lab", "cell", "cycle_no"]].drop_duplicates()
clean = df.merge(bad, how="left", indicator=True).query("_merge == 'left_only'")
df["ratio"] = df.groupby("cell")["capacity_ah"].transform(
    lambda s: s / s.rolling(WINDOW, center=True, min_periods=WINDOW // 2 + 1).median())


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT + name, dpi=130)
    plt.close(fig)


fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
for ax, data, title in zip(axes, (df, clean), ("all cycles", "flagged cycles removed")):
    for cell, g in data.groupby("cell"):
        ax.plot(g["cycle_no"], g["retention"], lw=1, label=cell)
    ax.axhline(0.8, color="grey", ls="--", lw=1)
    ax.set(title=title, xlabel="cycle")
axes[0].set_ylabel("capacity / rated capacity")
axes[1].legend()
save(fig, "fade_raw_vs_clean.png")

fig, ax = plt.subplots(figsize=(6, 4))
ax.hist(df["ratio"].dropna().clip(0.5, 1.2), bins=70)
ax.axvline(DIP, color="red", ls="--", label=f"dip threshold {DIP}")
ax.set(yscale="log", xlabel="capacity / rolling median (clipped to 0.5-1.2)", ylabel="cycles")
ax.legend()
save(fig, "ratio_histogram.png")

fig, ax = plt.subplots(figsize=(6, 4))
levels = np.arange(0.5, 1.0, 0.01)
ax.plot(levels, [(df["ratio"] < t).sum() for t in levels])
ax.axvline(DIP, color="red", ls="--")
ax.set(xlabel="threshold (fraction of rolling median)", ylabel="cycles flagged")
save(fig, "threshold_curve.png")

cells = df["cell"].unique()
fig, axes = plt.subplots(len(cells), 1, figsize=(8, 2.2 * len(cells)), sharex=True)
for ax, cell in zip(axes, cells):
    g, f = df[df["cell"] == cell], flagged[flagged["cell"] == cell]
    ax.plot(g["cycle_no"], g["capacity_ah"], lw=1)
    ax.scatter(f["cycle_no"], f["capacity_ah"], s=12, color="red", zorder=3)
    ax.set_ylabel(cell)
axes[-1].set_xlabel("cycle (red = flagged by suspect())")
save(fig, "suspect_overlay.png")
