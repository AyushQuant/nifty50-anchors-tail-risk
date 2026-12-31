from forecast import *
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as dates
from matplotlib.ticker import PercentFormatter
from scipy.stats import norm
from statsmodels.stats.proportion import proportion_confint
import hashlib

G = R / "figures"
daily = pd.read_csv(F / "daily.csv", parse_dates=["next_date", "date", "cutoff"])
pairs = pd.read_csv(T / "06_robustness.csv")
scores = pd.read_csv(T / "04_backtests.csv")
params = pd.read_csv(F / "monthly_parameters.csv")
assert len(daily) == 3474 and len(params) == 10164
assert not daily.isna().any().any()
assert (
    pd.read_csv(F / "failures.csv").empty
    and pd.read_csv(F / "bootstrap_failures.csv").empty
)
assert np.all(daily.cutoff.dt.to_period("M") < daily.next_date.dt.to_period("M"))
# Rebuild all QR forecasts from the saved coefficients and the predictor rows.
orig = x.set_index("next_date")
for (tau, cut), g in daily.groupby(["tau", "cutoff"]):
    p = params[(params.tau == tau) & (params.cutoff == str(cut.date()))].set_index(
        "model"
    )
    assert g.date.min() == cut
    v = orig.loc[g.next_date]
    for key, spec in models.items():
        for code, cols in spec.items():
            k = key + "_" + code
            np.testing.assert_allclose(
                v[cols].values @ p.loc[k, cols].values.astype(float), g[k], atol=1e-8
            )
assert (
    daily.query("tau==0.05").next_date.to_numpy()
    == daily.query("tau==0.1").next_date.to_numpy()
).all()
rows = []
for (split, t, h), g in daily.groupby(["split", "tau", "near_high252"]):
    n = len(g)
    hits = sum(g.target_pct < g.main_H)
    lo, hi = proportion_confint(hits, n, method="wilson")
    rows.append([split, t, h, n, hits, hits / n, lo, hi])
pd.DataFrame(
    rows, columns="split tau near_high252 n hits rate wilson_low wilson_high".split()
).to_csv(T / "state_coverage.csv", index=False)
hyp = []
for _, r in pairs.query("split=='test' and variant=='main'").iterrows():
    claim = {
        "C": "High adds to controls",
        "D": "High adds beyond distance",
        "H": "Low adds to H (exploratory)",
        "DH": "Low adds to DH (exploratory)",
    }[r.base]
    hyp.append(
        [
            claim,
            r.tau,
            "loss difference",
            r.delta,
            r.p,
            (
                "supported"
                if r.upper < 0
                else "unsupported" if r.lower <= 0 else "opposite direction (nominal)"
            ),
        ]
    )
for _, r in scores.query("model=='main_H'").iterrows():
    for measure in ["uc", "ind", "cc", "dq"]:
        p = r["p_" + measure]
        hyp.append(
            [
                r.split + " H calibration " + measure,
                r.tau,
                "breach rate",
                r.rate,
                p,
                "reject" if p < 0.05 else "do not reject",
            ]
        )
pd.DataFrame(
    hyp, columns=["hypothesis", "tau", "measure", "estimate", "p", "assessment"]
).to_csv(T / "07_hypotheses.csv", index=False)
navy = "#16364C"
teal = "#007967"
rust = "#AF482D"
grey = "#587180"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#ABBDC6",
        "axes.labelcolor": navy,
        "text.color": navy,
        "xtick.color": navy,
        "ytick.color": navy,
        "pdf.fonttype": 42,
    }
)


def finish(fig, name):
    for fmt in ["png", "pdf"]:
        fig.savefig(
            G / (name + "." + fmt), dpi=320, bbox_inches="tight", facecolor="white"
        )
    plt.close(fig)


fig, axes = plt.subplots(
    2, 1, figsize=(11, 6.2), height_ratios=[1.7, 1], layout="constrained"
)
z = daily.query("tau==.05 and split=='test'")
u = z.next_date
a, b = axes
a.plot(u, z.target_pct, color="#93AAB7", lw=0.65, label="Realized return")
a.plot(u, z.main_H, color=navy, lw=1.2, label="High-proximity QR")
hits = z[z.target_pct < z.main_H]
a.scatter(
    hits.next_date,
    hits.target_pct,
    color=rust,
    s=13,
    zorder=3,
    label=f"{len(hits)} breaches",
)
a.legend(ncol=3, frameon=False, loc="lower left")
a.set_ylabel("Daily log return (%)")
a.set_title("A    One-session-ahead 5% return threshold", loc="left", fontweight="bold")
a.set_ylim(-7.6, 5)
for ax in axes:
    ax.grid(axis="y", alpha=0.23)
    ax.set_xlim(u.min(), u.max())
    ax.xaxis.set_major_locator(dates.MonthLocator(bymonth=[1, 7]))
    ax.xaxis.set_major_formatter(dates.DateFormatter("%b %Y"))
b.plot(u, (z.target_pct < z.main_H).rolling(125).mean(), color=teal, lw=1.6)
b.axhline(0.05, color=rust, ls="--", lw=1)
b.yaxis.set_major_formatter(PercentFormatter(1, 0))
b.set_ylim(0, 0.13)
b.set_title("B    Trailing 125-session breach rate", loc="left", fontweight="bold")
b.set_ylabel("Share of sessions")
b.text(u.iloc[10], 0.056, "5% nominal", color=rust)
finish(fig, "01_risk")
fig, axes = plt.subplots(1, 2, figsize=(11, 6), sharey=True, layout="constrained")
labels = [
    "Primary",
    "Width 0.005",
    "Width 0.020",
    "200 sessions",
    "300 sessions",
    "Include 2010",
    "Omit VIX",
]
labels += ["With low breakout · " + v for v in labels]
order = ["main", "tight", "wide", "w200", "w300", "long", "noVIX"]
order += [v + "_LB" for v in order]
for ax, base, title in zip(
    axes,
    ["C", "D"],
    ["A    Conventional controls", "B    Controls and signed distance"],
):
    sub = (
        pairs.query("split=='test' and tau==.05 and base==@base")
        .set_index("variant")
        .loc[order]
    )
    ax.axvline(0, color=navy, lw=0.9, ls="--")
    ax.axhline(6.5, color="#C6D4DB")
    for i, (_, r) in enumerate(sub.iterrows()):
        ax.errorbar(
            r.delta * 1000,
            i,
            xerr=1.96 * r.se * 1000,
            fmt="o",
            color=teal if i < 7 else rust,
            ms=5,
            capsize=3,
            lw=1.3,
        )
    ax.set_title(title, loc="left", fontweight="bold")
    ax.set_yticks(range(14), labels)
    ax.grid(axis="x", alpha=0.18)
    ax.set_xlabel("Change in mean loss × 1,000")
axes[0].invert_yaxis()
lim = max(max(abs(v) for v in ax.get_xlim()) for ax in axes)
for ax in axes:
    ax.set_xlim(-lim, lim)
fig.suptitle(
    "5% test forecasts    |    Negative differences favor proximity    |    95% HAC intervals",
    fontsize=12,
)
finish(fig, "02_robustness")
fig, axes = plt.subplots(2, 1, figsize=(10, 6), layout="constrained")
loss = pd.read_csv(F / "losses.csv", parse_dates=["next_date"])
for ax, t in zip(axes, levels):
    s = loss.query("tau==@t and split=='test'")
    for j, i, label, col in [
        ("main_H", "main_C", "Controls", teal),
        ("main_DH", "main_D", "Controls and distance", rust),
    ]:
        ax.plot(s.next_date, (s[j] - s[i]).cumsum(), lw=1.6, label=label, color=col)
    ax.axhline(0, ls="--", lw=0.9, color=grey)
    ax.grid(axis="y", alpha=0.2)
    ax.set_title(f"{t:.0%} quantile", loc="left", weight="bold")
    ax.set_ylabel("Cumulative difference")
    ax.xaxis.set_major_formatter(dates.DateFormatter("%b %Y"))
axes[0].legend(frameon=False, ncol=2)
fig.suptitle(
    "Accumulated loss from adding high proximity    |    Below zero favors the indicator",
    fontsize=12,
)
finish(fig, "03_cumulative")
print("All 208,440 QR predictions reconstructed from monthly coefficients.")
