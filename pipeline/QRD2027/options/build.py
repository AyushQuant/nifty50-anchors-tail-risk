"""Audit an archived run. Execute from options/ after check_raw.py."""

import pandas as pd, numpy as np, json, hashlib
from pathlib import Path
from collect_options import url_for


def save(d, name):
    d.to_csv("tables/" + name + ".csv", index=False)


def read(p):
    return pd.read_csv(p, float_precision="round_trip")


master = read("../data/processed/master_dataset.csv")
assert master.date.is_unique and master.date.is_monotonic_increasing
assert (master.next_date.iloc[:-1].values == master.date.iloc[1:].values).all()
scope = master[master.date.between("2011-01-01", "2026-12-29")].copy()
a = read("archive/full_audit.csv")
from recover import recover

a = recover(a, master)
assert a.date.tolist() == scope.date.tolist() and len(a) == 3963
assert a.source_url.eq(a.date.map(url_for)).all()
pilot = read("pilot/pilot_audit.csv")
assert pilot.equals(read("pilot/pilot_features.csv")) and pilot.date.is_unique
assert (pilot.status == "ok").all()
assert (pilot.source_url == pilot.date.map(url_for)).all()
assert set(pilot.date) <= set(a.date)
p = pilot.merge(a, on="date", suffixes=("_pilot", "_run"), validate="1:1")
p["hash_match"] = p.sha256_pilot.eq(p.sha256_run).where(p.sha256_run.notna())
p["feature_match"] = (
    p.expiry_run.eq(p.expiry_pilot)
    & p.put_volume_run.eq(p.put_volume_pilot)
    & p.call_volume_run.eq(p.call_volume_pilot)
    & np.isclose(p.ovi_run, p.ovi_pilot)
).where(p.status_run.eq("ok"))
save(p, "pilot_comparison")
c = pd.DataFrame(
    [json.loads(f.read_text()) for f in sorted(Path("checks").glob("*.json"))]
)
assert set(c.date) == set(a.loc[a.sha256.notna(), "date"])
for r in c.itertuples():
    path = Path("archive/raw") / (r.date + ".zip")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == r.sha256
b = a.merge(c, on="date", how="left", suffixes=("", "_check"), validate="1:1")
assert (b.sha256.dropna() == b.sha256_check.dropna()).all()
ok = b.status.eq("ok")
agree = (
    b.check.eq("ok")
    & b.expiry.eq(b.expiry_check)
    & b.nifty_option_rows.eq(b.option_rows)
)
for field in [
    "dte",
    "futures_close",
    "futures_volume",
    "ovi",
    "put_volume",
    "call_volume",
    "put_active",
    "call_active",
    "put_listed",
    "call_listed",
]:
    agree &= np.isclose(b[field], b[field + "_check"], atol=1e-11, rtol=1e-12)
b["independent_match"] = agree.where(ok)
save(b, "raw_reconstruction")
assert agree[ok].all(), b.loc[ok & ~agree, ["date", "check"]]
assert (
    b.loc[ok, "put_volume"] + b.loc[ok, "call_volume"]
    <= b.loc[ok, "same_expiry_volume"]
).all()
assert (b.loc[ok, "same_expiry_volume"] <= b.loc[ok, "total_option_volume"]).all()
# Keep newly reconstructed and supplied pilot evidence distinct.
ledger = a[
    [
        "date",
        "source_url",
        "sha256",
        "bytes",
        "status",
        "error",
        "initial_status",
        "initial_error",
        "reparsed",
    ]
].copy()
ledger["raw_path"] = ("archive/raw/" + a.date + ".zip").where(a.sha256.notna())
ledger["request_in_run"] = a.status.ne("not_attempted")
ledger = ledger.merge(
    p[["date", "sha256_pilot", "bytes_pilot", "hash_match", "feature_match"]],
    on="date",
    how="left",
)
ledger["pilot_only"] = ledger.status.ne("ok") & ledger.sha256_pilot.notna()
ledger.to_csv("source_ledger.csv", index=False)
feat = b[
    [
        "date",
        "format",
        "expiry",
        "dte",
        "futures_close",
        "futures_volume",
        "nifty_option_rows",
        "put_volume",
        "call_volume",
        "put_listed",
        "call_listed",
        "put_active",
        "call_active",
        "ovi",
        "pcr",
        "nifty_close",
        "underlying_max_abs_diff",
        "eligible_count",
        "tie",
        "same_expiry_volume",
        "total_option_volume",
        "put_top_share",
        "call_top_share",
        "lot_sizes",
    ]
].copy()
feat.loc[~ok, feat.columns[1:]] = np.nan
feat["options_status"] = a.status
feat["pilot_ovi"] = feat.date.map(pilot.set_index("date").ovi)
feat["raw_available"] = a.sha256.notna()
feat["ovi_valid"] = ok
assert np.allclose(feat.nifty_close[ok], scope.nifty.to_numpy()[ok])
assert np.allclose(np.log(feat.put_volume[ok] / feat.call_volume[ok]), feat.ovi[ok])
assert (
    (pd.to_datetime(feat.expiry[ok]) - pd.to_datetime(feat.date[ok]))
    .dt.days.eq(feat.dte[ok])
    .all()
)
assert feat.dte[ok].between(10, 50).all()
feat["thin_one"] = (feat[["put_active", "call_active"]].min(axis=1) == 1).where(ok)
feat["thin_two"] = (feat[["put_active", "call_active"]].min(axis=1) <= 2).where(ok)
adjacent = ok & ok.shift(fill_value=False)
feat["expiry_roll"] = feat.expiry.ne(feat.expiry.shift()).where(adjacent)
feat["ovi_change"] = feat.ovi.diff().where(adjacent)
feat["wing_volume"] = feat.put_volume + feat.call_volume
feat["basis_pct"] = 100 * (feat.futures_close / feat.nifty_close - 1)
feat.to_csv("daily_options.csv", index=False)
m = master.merge(feat, on="date", how="left", validate="1:1", sort=False)
m["options_status"] = m.options_status.fillna("outside_origin_range")
years = m.next_date.str[:4]
m["target_split"] = np.select(
    [
        years.between("2011", "2019"),
        years.between("2020", "2022"),
        years.between("2023", "2026"),
    ],
    ["training", "validation", "test"],
    "outside",
)
m["paired_ovi"] = m.ovi.notna() & m.target_split.ne("outside") & m.eligible252.eq(1)
m.to_csv("master_with_ovi.csv", index=False)
pd.testing.assert_frame_equal(
    master, read("master_with_ovi.csv")[master.columns], check_exact=True
)
s = m[m.date.isin(a.date)].copy()
s["year"] = s.date.str[:4]
s["attempted"] = s.options_status.ne("not_attempted")
s["failed"] = s.options_status.eq("failed")
s["underlying_diff_over_001"] = s.underlying_max_abs_diff.gt(0.0100001)
s["max_share"] = s[["put_top_share", "call_top_share"]].max(axis=1)
s["abs_change"] = s.ovi_change.abs()
s["volume_share"] = s.wing_volume / s.same_expiry_volume
s["expiry_weekday"] = pd.to_datetime(s.expiry).dt.day_name()
s["active_min"] = s[["put_active", "call_active"]].min(axis=1)
s["basis_abs"] = s.basis_pct.abs()
s["roll"] = s.expiry_roll.eq(True)
s["thin"] = s.thin_one.eq(True)
s["two"] = s.thin_two.eq(True)
annual = (
    s.groupby("year")
    .agg(
        origins=("date", "size"),
        attempted=("attempted", "sum"),
        raw=("raw_available", "sum"),
        valid=("ovi", "count"),
        failed=("failed", "sum"),
        pilot_n=("pilot_ovi", "count"),
        dte_min=("dte", "min"),
        dte_median=("dte", "median"),
        dte_max=("dte", "max"),
        rolls=("roll", "sum"),
        one_active=("thin", "sum"),
        at_most_two=("two", "sum"),
        min_active_median=("active_min", "median"),
        put_median=("put_volume", "median"),
        call_median=("call_volume", "median"),
        wing_share_median=("volume_share", "median"),
        median_option_rows=("nifty_option_rows", "median"),
        median_largest_strike_share=("max_share", "median"),
        underlying_compared=("underlying_max_abs_diff", "count"),
        underlying_diff_over_001=("underlying_diff_over_001", "sum"),
        ovi_mean=("ovi", "mean"),
        ovi_sd=("ovi", "std"),
    )
    .reset_index()
)
annual["missing"] = annual.origins - annual.valid
annual["coverage_pct"] = 100 * annual.valid / annual.origins
save(annual, "annual")
paired = m[m.target_split != "outside"].copy()
period = (
    paired.groupby("target_split", sort=False)
    .agg(
        first_target=("next_date", "min"),
        last_target=("next_date", "max"),
        first_origin=("date", "min"),
        last_origin=("date", "max"),
        targets=("date", "size"),
        raw=("raw_available", "sum"),
        valid=("paired_ovi", "sum"),
        pilot=("pilot_ovi", "count"),
        near_high=("near_high252", "sum"),
        near_low=("near_low252", "sum"),
    )
    .reset_index()
)
assert period.targets.tolist() == [2226, 748, 989]
period["coverage_pct"] = 100 * period.valid / period.targets
period["missing"] = period.targets - period.valid
for side in ["high", "low"]:
    period["valid_near_" + side] = (
        paired[paired.paired_ovi]
        .groupby("target_split")["near_" + side + "252"]
        .sum()
        .reindex(period.target_split, fill_value=0)
        .to_numpy()
    )
save(period, "target_periods")
save(
    m[
        (m.ovi.isna() | ~m.paired_ovi)
        & (m.date.isin(a.date) | m.target_split.ne("outside"))
    ][
        ["date", "next_date", "target_split", "options_status", "pilot_ovi", "ovi"]
    ].merge(
        a[["date", "error"]], how="left"
    ),
    "exclusions",
)
save(
    s[
        s.thin
        | s.two
        | s.underlying_diff_over_001
        | s.basis_abs.gt(3)
        | s.ovi.abs().gt(3)
    ][
        [
            "date",
            "expiry",
            "dte",
            "put_active",
            "call_active",
            "basis_pct",
            "underlying_max_abs_diff",
            "ovi",
            "put_volume",
            "call_volume",
        ]
    ],
    "review_flags",
)
save(
    s.groupby(["year", "format", "expiry_weekday", "lot_sizes"], dropna=False)
    .size()
    .rename("sessions")
    .reset_index(),
    "structure",
)
save(
    s[s.ovi.notna()]
    .groupby(["format", "dte", "eligible_count", "tie"], dropna=False)
    .size()
    .rename("sessions")
    .reset_index(),
    "expiry_selection",
)
save(
    s[s.ovi_change.notna()]
    .groupby("expiry_roll")
    .agg(
        n=("ovi", "size"),
        mean_abs_change=("abs_change", "mean"),
        median_abs_change=("abs_change", "median"),
        sd_change=("ovi_change", "std"),
    )
    .reset_index(),
    "rolls",
)
save(
    s[s.ovi.notna()]
    .groupby("format")
    .agg(
        n=("ovi", "size"),
        first=("date", "min"),
        last=("date", "max"),
        median_rows=("nifty_option_rows", "median"),
        wing_volume_median=("wing_volume", "median"),
        largest_strike_median=("max_share", "median"),
        underlying_checks=("underlying_max_abs_diff", "count"),
        max_underlying_difference=("underlying_max_abs_diff", "max"),
    )
    .reset_index(),
    "formats",
)
valid = s[s.ovi.notna()].copy()
valid["state"] = np.select(
    [
        valid[k].eq(1)
        for k in ["near_high252", "break_high252", "near_low252", "break_low252"]
    ],
    ["near high", "high breakout", "near low", "low breakout"],
    "interior",
)
valid["vix_band"] = pd.cut(
    valid.vix,
    [-np.inf, 15, 20, 25, np.inf],
    right=False,
    labels=["<15", "15–<20", "20–<25", "25+"],
)
valid["support"] = np.select([valid.thin, valid.two], ["one", "two"], "three or more")
rows = []
for by in [
    "all",
    "target_split",
    "year",
    "format",
    "state",
    "near_high252",
    "near_low252",
    "support",
    "vix_band",
    "expiry_roll",
]:
    for label, g in (
        [("all", valid)] if by == "all" else valid.groupby(by, observed=True)
    ):
        y = g.ovi
        d = dict(
            group=by,
            label=label,
            n=len(g),
            first=g.date.min(),
            last=g.date.max(),
            mean=y.mean(),
            sd=y.std(),
            min=y.min(),
            p05=y.quantile(0.05),
            q1=y.quantile(0.25),
            median=y.median(),
            q3=y.quantile(0.75),
            p95=y.quantile(0.95),
            max=y.max(),
            skew=y.skew(),
            excess_kurt=y.kurt(),
            positive=(y > 0).mean(),
            mean_vix=g.vix.mean(),
        )
        for col in ["vix", "log_high252", "near_high252", "near_low252", "dte"]:
            if len(g) > 2 and g[col].nunique() > 1:
                d[col + "_pearson"] = y.corr(g[col])
                d[col + "_spearman"] = y.rank().corr(g[col].rank())
        rows.append(d)
save(rows if isinstance(rows, pd.DataFrame) else pd.DataFrame(rows), "descriptive")
print(period.to_string(index=False))
print("Features", len(valid), "raw", len(c), "pilot matches", p.feature_match.sum())
# Never calculate changes across a missing origin or bridge the archive boundary.
s["month"] = s.date.str[:7]
s["expiry_backward"] = s.roll & pd.to_datetime(s.expiry).diff().dt.days.lt(0)
s["quarter"] = pd.to_datetime(s.date).dt.to_period("Q").astype(str)
s["expiry_label"] = pd.to_datetime(s.expiry).dt.day_name()
s["format_change"] = (
    s.format.notna() & s.format.shift().notna() & s.format.ne(s.format.shift())
)
s["max_top_share"] = s[["put_top_share", "call_top_share"]].max(axis=1)
s["missing"] = s.ovi.isna().astype(int)
s["one_volume"] = s.wing_volume.eq(1)
s["volume_jump"] = np.log(s.wing_volume).diff()
s["abs_volume_jump"] = s.volume_jump.abs()
s["roll_type"] = np.select(
    [s.expiry_backward, s.roll, s.ovi_change.notna()],
    ["earlier", "later", "same"],
    "no comparison",
)
save(
    s.groupby("month")
    .agg(
        origins=("date", "size"),
        n=("ovi", "count"),
        missing=("missing", "sum"),
        one=("thin", "sum"),
        two_or_less=("two", "sum"),
        median_minimum_active=("active_min", "median"),
        median_contracts=("wing_volume", "median"),
        median_largest_share=("max_top_share", "median"),
        mean_ovi=("ovi", "mean"),
        sd_ovi=("ovi", "std"),
    )
    .reset_index(),
    "monthly",
)
save(
    s.loc[
        s.roll,
        [
            "date",
            "expiry",
            "dte",
            "roll_type",
            "ovi",
            "ovi_change",
            "put_volume",
            "call_volume",
            "volume_jump",
        ],
    ],
    "expiry_roll_dates",
)
save(
    s.loc[s.abs_volume_jump.notna()].nlargest(25, "abs_volume_jump")[
        [
            "date",
            "format",
            "expiry",
            "dte",
            "roll_type",
            "volume_jump",
            "wing_volume",
            "put_active",
            "call_active",
            "ovi",
        ]
    ],
    "volume_changes",
)
save(
    s.groupby(["year", "expiry_label"], observed=True)
    .size()
    .unstack(fill_value=0)
    .reset_index(),
    "expiry_weekdays",
)
for label, lo, hi in [
    ("legacy", "2011-01-01", "2024-07-05"),
    ("UDiFF", "2024-07-08", "2026-12-29"),
]:
    sample = s[s.date.between(lo, hi) & s.ovi.notna()]
    assert sample.format.eq(label).all()
missing = s[s.ovi.isna()].copy()
missing["block"] = s.ovi.notna().cumsum().loc[missing.index]
save(
    missing.groupby(["block", "options_status"])
    .agg(first=("date", "min"), last=("date", "max"), sessions=("date", "size"))
    .reset_index(),
    "missing_spells",
)
assert not (m.ovi.notna() & m.options_status.ne("ok")).any()
assert np.isfinite(m.ovi.dropna()).all()
assert m.loc[m.paired_ovi, "date"].lt(m.loc[m.paired_ovi, "next_date"]).all()
assert np.allclose(pilot.ovi, np.log(pilot.put_volume / pilot.call_volume))
assert np.allclose(pilot.nifty_close, pilot.date.map(master.set_index("date").nifty))
