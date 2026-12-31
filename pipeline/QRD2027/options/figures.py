"""Descriptive charts. Never accesses outcomes."""

from pathlib import Path
import pandas as pd, numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import PercentFormatter
from matplotlib.colors import LinearSegmentedColormap

navy, teal, clay, grey = "#15364C", "#007D74", "#B04B28", "#61788A"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#A8BBC8",
        "text.color": navy,
        "axes.labelcolor": navy,
        "xtick.color": navy,
        "ytick.color": navy,
        "pdf.fonttype": 42,
    }
)


def export(fig, name):
    for ext in ["png", "pdf"]:
        fig.savefig("figures/" + name + "." + ext, dpi=240, bbox_inches="tight")
    plt.close(fig)


def label(ax, title):
    ax.set_title(title, loc="left", fontsize=12, pad=10, weight="bold")
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=0.21)


m = (
    pd.read_csv(
        "master_with_ovi.csv",
        usecols=[
            "date",
            "ovi",
            "vix",
            "log_high252",
            "near_high252",
            "near_low252",
            "break_high252",
            "break_low252",
            "dte",
            "put_active",
            "call_active",
            "wing_volume",
            "options_status",
        ],
        parse_dates=["date"],
    )
    .set_index("date")
    .loc["2011":]
)
s = m.dropna(subset=["ovi"]).copy()
a = pd.read_csv("tables/annual.csv")
fig, axes = plt.subplots(
    3, 1, figsize=(11, 8), layout="constrained", height_ratios=[1, 1.8, 1]
)
x = a.year
ax = axes[0]
ax.bar(x, a.origins, color="#D9E3EA", label="Master origins")
ax.bar(x, a.valid, color=teal, label="Valid OVI")
for y, n in zip(x, a.valid):
    ax.text(y, n + 5, str(n), ha="center", fontsize=8)
ax.set_xticks(x)
ax.set_ylim(0, 330)
ax.set_ylabel("Sessions")
ax.legend(loc="upper left", ncol=2, frameon=False, bbox_to_anchor=(0, 1.04))
label(ax, "A    Daily observations by origin year")
ax = axes[1]
ax.axhline(0, color=navy, lw=0.7)
ax.scatter(s.index, s.ovi, s=4, color=teal, alpha=0.58, linewidths=0)
ax.set_ylabel("ln(put / call volume)")
label(ax, "B    OTM volume imbalance   ·   Positive values indicate more put contracts")
ax = axes[2]
ax.scatter(
    s.index,
    s[["put_active", "call_active"]].min(axis=1),
    color=grey,
    s=4,
    alpha=0.6,
    linewidths=0,
)
ax.axhline(1, color=clay, ls="--", lw=0.9)
label(ax, "C    Active strikes on the less populated wing")
ax.set_ylabel("Strike count")
for ax in axes[1:]:
    ax.set_xlim(pd.Timestamp("2011-01-01"), pd.Timestamp("2026-12-31"))
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.axvline(pd.Timestamp("2024-07-08"), ls=":", color=clay, lw=1)
axes[2].text(
    pd.Timestamp("2024-07-08"),
    0.95,
    " UDiFF",
    transform=axes[2].get_xaxis_transform(),
    va="top",
    color=clay,
)
export(fig, "coverage_and_support")
fig, axes = plt.subplots(2, 2, figsize=(11, 7.6), layout="constrained")
ax = axes[0, 0]
ax.hist(s.ovi, bins=45, color=teal)
ax.axvline(0, color=navy, ls="--")
ax.set_xlabel("OVI")
ax.set_ylabel("Sessions")
label(ax, f"A    Distribution   ·   {len(s):,} valid sessions")
ax = axes[0, 1]
ax.scatter(s.vix, s.ovi, alpha=0.32, s=8, color=teal, linewidths=0)
ax.set_xlabel("India VIX close (%)")
ax.set_ylabel("OVI")
label(ax, "B    Implied volatility")
ax = axes[1, 0]
mask = s.near_high252.eq(1)
for cond, color, title in [(~mask, grey, "Other"), (mask, clay, "Near high")]:
    ax.scatter(
        s.loc[cond, "log_high252"],
        s.loc[cond, "ovi"],
        alpha=0.45,
        s=9,
        color=color,
        linewidths=0,
        label=title,
    )
ax.set_xlabel("ln(close / prior 252-session high)")
ax.set_ylabel("OVI")
ax.legend(frameon=False, ncol=2, fontsize=8)
label(ax, "C    Signed high distance")
ax = axes[1, 1]
groups = ["Near high", "High break", "Interior", "Near low", "Low break"]
states = np.select(
    [
        s[k].eq(1)
        for k in ["near_high252", "break_high252", "near_low252", "break_low252"]
    ],
    [groups[j] for j in [0, 1, 3, 4]],
    "Interior",
)
v = [s.ovi[states == g] for g in groups]
b = ax.boxplot(
    v,
    vert=False,
    patch_artist=True,
    showfliers=False,
    medianprops={"color": navy, "linewidth": 1.7},
    boxprops={"facecolor": "#AADED4", "edgecolor": teal},
)
ax.set_yticks(
    range(1, 6), [g + " (" + str(len(w)) + ")" for g, w in zip(groups, v)], fontsize=9
)
ax.invert_yaxis()
ax.axvline(0, color=grey, ls=":", lw=1)
ax.set_xlabel("OVI   ·   Outlying points hidden")
label(ax, "D    Reference states")
export(fig, "ovi_relationships")
