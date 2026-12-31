from read_data import *
import csv, hashlib

raw = Path("data/raw")
out = Path("data/processed")
tables = Path("results/tables")


def save(x, name):
    x.to_csv(tables / (name + ".csv"))


cols = ["open", "high", "low", "close"]
records = []
for f in sorted(raw.iterdir()):
    if f.suffix not in [".pr", ".csv"]:
        continue
    d = pd.Timestamp(f.stem)
    rows = list(csv.reader(f.read_text(errors="replace").splitlines()))[1:]
    for row in rows:
        if len(row) < 7:
            continue
        pr = f.suffix == ".pr"
        name = row[int(pr)].lower().strip()
        if name not in ["nifty 50", "cnx nifty", "s&p cnx nifty", "india vix"]:
            continue
        if not pr:
            assert pd.to_datetime(row[1], dayfirst=True) == d, (f, row)
        j = 3 if pr else 2
        records.append(
            [
                d,
                "v" if "vix" in name else "n",
                *row[j : j + 4],
                float(row[2]) if pr else None,
            ]
        )
official = pd.DataFrame(
    records, columns=["date", "asset", *cols, "previous"]
).set_index("date")
feeds = {}
for k, s in [("n", "NSEI"), ("v", "INDIAVIX")]:
    feeds[k + "NSE"] = official.loc[official.asset.eq(k), cols].apply(
        pd.to_numeric, errors="coerce"
    )
    feeds[k + "Yahoo"] = series(s)[cols].round(2)
    feeds[k + "Upstox"] = vendor(k)
summary = []
flags = []
for key, x in feeds.items():
    dup = x.index.duplicated(False)
    missing = x.isna().any(axis=1)
    invalid = (x <= 0).any(axis=1) | (x.high < x.max(axis=1)) | (x.low > x.min(axis=1))
    flat = x.high.eq(x.low)
    summary.append(
        [
            key,
            x.index.min(),
            x.index.max(),
            len(x),
            x.close.count(),
            dup.sum(),
            missing.sum(),
            invalid.sum(),
            flat.sum(),
        ]
    )
    flags.append(
        x.assign(
            feed=key, duplicate=dup, incomplete=missing, invalid=invalid, flat=flat
        ).loc[dup | missing | invalid | flat]
    )
    if key.endswith("NSE"):
        assert x.loc[dup].drop_duplicates().index.is_unique
        dup = x.index.duplicated()
    feeds[key] = x.close.where(~dup & ~missing & ~invalid).groupby(level=0).first()
coverage = pd.DataFrame(
    summary,
    columns="feed first last rows closes duplicate_rows incomplete invalid flat".split(),
).set_index("feed")
save(coverage, "coverage")
save(pd.concat(flags), "candle_flags")
a = pd.DataFrame(feeds).sort_index()
for s in ["BSESN", "SBIN.NS", "RELIANCE.NS", "INFY.NS"]:
    x = series(s)
    a[s] = x.close.reindex(a.index)
    a[s + "_volume"] = x.volume.reindex(a.index)
    assert x.close.dropna().index.difference(a.index).empty
a["bank"] = vendor("b").groupby(level=0).close.first()
assert vendor("b").index.difference(a.index).empty
for k in "nv":
    x = a[[k + t for t in ["NSE", "Yahoo", "Upstox"]]]
    a[k] = x.bfill(axis=1).iloc[:, 0]  # same date only
    a[k + "_source"] = x.notna().idxmax(axis=1).str[1:].where(a[k].notna())
    a[k + "_spread"] = (x.max(axis=1) - x.min(axis=1)).round(6)
a.index.name = "date"
save(a, "reconciliation")
save(a.loc[(a.n_spread > 0.02) | (a.v_spread > 0.02)], "price_conflicts")
cal = a.loc[a.n.notna()].copy()
assert a.loc[a.n.isna(), "v"].isna().all()
p = cal.n
assert p.index.equals(vendor("n").index)
check = official.loc[official.asset.eq("n"), "previous"].dropna()
print("prior differences", (check - p.shift()).abs().loc[lambda x: x > 0.02].head())
print(
    coverage,
    cal.n_source.value_counts(),
    cal.v_source.value_counts(),
    cal.v.isna().sum(),
)
print(a.loc[a.n.isna(), ["SBIN.NS", "BSESN"]])
print(cal.loc[cal.n_spread > 0.1, ["nNSE", "nYahoo", "nUpstox"]].head())
# Independent date evidence and gaps
cal["corroborated"] = (
    cal[["nNSE", "nYahoo", "vYahoo", "bank", "BSESN"]].notna().any(axis=1)
)
assert cal.corroborated.all()
save(cal.loc[cal.index.dayofweek >= 5], "weekend_sessions")
save(cal.loc[cal.nYahoo.isna() | cal.vYahoo.isna() | cal.v.isna()], "gaps")
save(
    pd.DataFrame(
        index=pd.date_range(p.index.min(), p.index.max(), freq="B")
        .difference(p.index)
        .rename("date")
    ).assign(reason="No NIFTY session in reconciled feeds"),
    "absent_weekdays",
)
save(
    cal.groupby(cal.index.year).agg(
        {
            "n": "count",
            "v": "count",
            "nNSE": "count",
            "nYahoo": "count",
            "vNSE": "count",
            "vYahoo": "count",
        }
    ),
    "annual",
)
m = pd.DataFrame(index=p.index)
descriptions = {}


def add(name, s, note):
    m[name] = s
    descriptions[name] = note


add("nifty", p, "NIFTY 50 price index close, points")
r = 100 * np.log(p / p.shift())
add("return_pct", r, "100 ln(P[t]/P[t-1]), percent")
add("next_date", p.index.to_series().shift(-1), "Target session in India, audit only")
add("target_pct", r.shift(-1), "Next session percentage log return, outcome only")
add(
    "hv20",
    r.rolling(20).std(),
    "Sample SD of 20 daily percentage returns through t, daily units",
)
for w in [20, 60]:
    add(
        f"mom{w}",
        r.rolling(w).sum(),
        f"Sum of last {w} percentage log returns through t",
    )
windows = [252, 200, 300]
for w in windows:
    for side, fn, sign in [("high", "max", 1), ("low", "min", -1)]:
        lab = side + str(w)
        ref = getattr(p.shift().rolling(w), fn)()
        z = np.log(p / ref)
        add(lab, ref, f"{fn} of preceding {w} closes, points, excludes t")
        add("log_" + lab, z, f"ln(P[t]/{lab}), natural log units")
        add(
            "near_" + lab,
            (-sign * z).between(0, 0.01).astype("Int8").where(z.notna()),
            f"1 within 0.01 inclusive on inside of {lab}, including ties",
        )
        add(
            "break_" + lab,
            (sign * z > 0).astype("Int8").where(z.notna()),
            f"1 strictly beyond {lab}, 0 otherwise",
        )
# Only now attach implied volatility
add("vix", cal.v, "India VIX close, annualized volatility in percent")
for k, label in [("n", "nifty"), ("v", "vix")]:
    add(
        label + "_source",
        cal[k + "_source"],
        "Selected same-session close provider, metadata",
    )
stats = []
events = []
for w in windows:
    ok = m[[f"high{w}", "target_pct", "hv20", "mom60", "vix"]].notna().all(axis=1)
    add(
        f"eligible{w}",
        ok.astype(int),
        f"Complete predictors and outcome for {w}, sample mask only",
    )
    y = m.target_pct[ok]
    q = y.quantile(0.05)
    stats.append(
        [
            w,
            len(y),
            y.index.min(),
            y.index.max(),
            m.next_date[ok].max(),
            q,
            y.quantile(0.01),
        ]
    )
    masks = (
        m[[f"{a}_{s}{w}" for s in ["high", "low"] for a in ["near", "break"]]]
        .fillna(0)
        .astype(bool)
    )
    assert masks.sum(axis=1).max() == 1
    masks["interior"] = ~masks.any(axis=1)
    for label, mask in masks.items():
        selected = mask & ok
        z = y[mask.loc[y.index]]
        events.append(
            [
                w,
                label,
                len(z),
                100 * len(z) / len(y),
                (selected & ~selected.shift(fill_value=False)).sum(),
                0.05 * len(z),
                (z <= q).sum(),
                (z <= y.quantile(0.01)).sum(),
                (z <= -2).sum(),
            ]
        )
samples = pd.DataFrame(
    stats, columns="window n first_origin last_origin last_target q05 q01".split()
).set_index("window")
events = pd.DataFrame(
    events,
    columns="window state n share_pct runs nominal_5pct below_q05 below_q01 at_or_below_minus2".split(),
).set_index("window")
save(samples, "samples")
save(events, "states")
print(samples, events.loc[252].to_string())
save(m.isna().sum().to_frame("missing").assign(available=m.count()), "missing")
m.to_csv(out / "master_dataset.csv")
dictionary = (
    pd.Series(
        {"date": "NIFTY session, India local date", **descriptions}, name="definition"
    )
    .rename_axis("field")
    .reset_index()
)
dictionary.to_csv(out / "data_dictionary.csv", index=False)
base = m[m.eligible252 == 1]


def describe(x):
    x = x.select_dtypes("number").astype(float)
    return x.describe(percentiles=[0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99]).T.assign(
        skew=x.skew(), excess_kurtosis=x.kurt(), pearson_kurtosis=x.kurt() + 3
    )


save(describe(m), "descriptive_full")
save(describe(base), "descriptive_252")
save(
    base.select_dtypes("number")
    .drop(columns=["eligible252", "eligible200", "eligible300"])
    .corr(),
    "correlations",
)
save(
    m.loc[
        (r.abs() >= 5) | (m.vix.pct_change(fill_method=None).abs() >= 0.3),
        ["nifty", "return_pct", "vix", "nifty_source", "vix_source"],
    ],
    "large_moves",
)
for k in "nv":
    x = cal[[k + "NSE", k + "Yahoo", k + "Upstox"]].dropna(subset=[k + "NSE"]).copy()
    x["yahoo_minus_nse"] = x.iloc[:, 1] - x.iloc[:, 0]
    save(x, k + "_official_checks")
print(describe(m).loc["return_pct"].to_dict())
assert not a.loc[a.n.isna()].filter(like="_volume").gt(0).any().any()
assert (check - p.shift()).abs().dropna().max() < 0.011
# All adjacent sessions, verified without deleting rows on predictor gaps
np.testing.assert_allclose(m.target_pct.iloc[:-1], 100 * np.diff(np.log(p)), atol=1e-10)
assert m.next_date.iloc[:-1].tolist() == list(vendor("n").index[1:])
for w in windows:
    blocks = np.lib.stride_tricks.sliding_window_view(p.to_numpy()[:-1], w)
    for side, fun in [("high", np.max), ("low", np.min)]:
        np.testing.assert_array_equal(m[side + str(w)].iloc[w:], fun(blocks, axis=1))
    assert events.loc[w].n.sum() == samples.loc[w, "n"]
save(
    cal.loc[cal.v_spread > 0.02]
    .groupby(lambda d: d.year)
    .size()
    .to_frame("vix_spread_over_002"),
    "vix_conflicts_by_year",
)
save(
    pd.DataFrame(
        {
            "gap_days": m.next_date.sub(m.index.to_series()).dt.days,
            "next_date": m.next_date,
            "target_pct": m.target_pct,
            "n_source": cal.n_source,
            "next_source": cal.n_source.shift(-1),
        }
    ),
    "target_audit",
)
with pd.ExcelWriter(
    out / "master_dataset.xlsx", engine="xlsxwriter", datetime_format="yyyy-mm-dd"
) as writer:
    book = writer.book
    head = book.add_format(
        dict(bold=True, bg_color="#16334B", font_color="white", valign="vcenter")
    )
    decimal = book.add_format({"num_format": "0.0000;[Red](0.0000);0.0000"})
    for title, frame in [
        ("Sessions", m.reset_index()),
        ("Definitions", dictionary),
        ("Samples", samples.reset_index()),
        ("Events", events.reset_index()),
        ("Coverage", coverage.reset_index()),
    ]:
        frame.to_excel(writer, sheet_name=title, index=False)
        sheet = writer.sheets[title]
        sheet.freeze_panes(1, 1)
        sheet.hide_gridlines(2)
        sheet.set_row(0, 26)
        sheet.autofilter(0, 0, len(frame), len(frame.columns) - 1)
        for j, key in enumerate(frame):
            sheet.write(0, j, key, head)
            sheet.set_column(
                j,
                j,
                92 if key == "definition" else max(16, len(key) + 5),
                decimal if frame[key].dtype.kind == "f" else None,
            )
        sheet.set_tab_color("#14786C" if title == "Sessions" else "#335778")
        if title == "Sessions":
            sheet.conditional_format(
                "E2:E" + str(len(frame) + 1),
                {
                    "type": "cell",
                    "criteria": "<=",
                    "value": -2,
                    "format": book.add_format({"bg_color": "#FDE2D8"}),
                },
            )
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

figdir = Path("results/figures")
navy, green, rust = "#16334B", "#007D75", "#BE4829"
plt.rcParams.update(
    {
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#ABC1CB",
        "text.color": navy,
        "axes.labelcolor": navy,
        "font.size": 10,
    }
)


def export(fig, name):
    fig.tight_layout()
    fig.savefig(figdir / (name + ".png"), dpi=170, bbox_inches="tight")
    plt.close(fig)


fig, ax = plt.subplots(4, 1, figsize=(12, 9), sharex=True)
for axis, col, title, c in zip(
    ax,
    ["nifty", "return_pct", "hv20", "vix"],
    [
        "NIFTY 50  |  index points",
        "Daily log return  |  %",
        "20-session volatility  |  daily %",
        "India VIX  |  annualized %",
    ],
    [navy, green, rust, navy],
):
    axis.plot(m.index, m[col], color=c, lw=0.85)
    axis.set_title(title, loc="left", weight="bold")
    axis.grid(axis="y", alpha=0.2)
export(fig, "market_history")
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
for i, axis in enumerate(ax):
    axis.hist(r.dropna(), bins=150, color=green if not i else navy)
    axis.set(
        xlabel="Daily log return (%)",
        ylabel="Sessions",
        title=["Full distribution", "Tails on a logarithmic count scale"][i],
    )
    if i:
        axis.set_yscale("log")
export(fig, "distribution")
fig, ax = plt.subplots(2, 1, figsize=(12, 6), sharex=True)
for axis, side, c in zip(ax, ["high", "low"], [green, rust]):
    z = m["log_" + side + "252"]
    axis.plot(z, color=navy, lw=0.7)
    for state, color in [("near", c), ("break", "#D18B10")]:
        points = z[m[state + "_" + side + "252"].eq(1)]
        axis.scatter(points.index, points, s=5, c=color, label=state)
    axis.legend(ncol=2)
    axis.set_ylabel("ln(close / prior " + side + ")")
fig.suptitle("Distance from the preceding 252-session extremes", weight="bold")
export(fig, "anchors")
fig, ax = plt.subplots(figsize=(9, 7))
corr = (
    base[
        [
            "return_pct",
            "target_pct",
            "hv20",
            "vix",
            "mom20",
            "mom60",
            "log_high252",
            "log_low252",
            "near_high252",
            "near_low252",
            "break_high252",
            "break_low252",
        ]
    ]
    .astype(float)
    .corr()
)
im = ax.imshow(corr, vmin=-1, vmax=1, cmap="RdBu_r")
ax.set_xticks(range(len(corr)), corr.columns, rotation=55, ha="right")
ax.set_yticks(range(len(corr)), corr.columns)
for (i, j), v in np.ndenumerate(corr.values):
    ax.text(
        j,
        i,
        f"{v:.2f}",
        ha="center",
        va="center",
        fontsize=8,
        color="white" if abs(v) > 0.55 else navy,
    )
ax.set_title("Pearson correlations  |  252-session complete sample", pad=16)
export(fig, "correlations")
