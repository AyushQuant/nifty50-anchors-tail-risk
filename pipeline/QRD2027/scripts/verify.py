import pandas as pd, numpy as np, json
from pathlib import Path
from openpyxl import load_workbook

p = Path("data/processed")
x = pd.read_csv(p / "master_dataset.csv", parse_dates=["date", "next_date"])
wb = load_workbook(p / "master_dataset.xlsx", read_only=True)
rows = wb["Sessions"].values
y = pd.DataFrame(rows, columns=next(rows)).fillna(np.nan)
pd.testing.assert_frame_equal(
    x, y, check_dtype=False, check_exact=False, atol=1e-10, rtol=1e-12
)
assert list(x) == pd.read_csv(p / "data_dictionary.csv").field.tolist()
assert x.date.is_monotonic_increasing and x.date.is_unique
assert len(x) == 4458 and x.eligible252.sum() == 4205
for w in (200, 252, 300):
    for side, sign in [("high", 1), ("low", -1)]:
        k = side + str(w)
        delta = np.log(x.nifty / x[k]) * sign
        assert np.allclose(x["near_" + k][w:], delta[w:].between(-0.01, 0))
        assert np.allclose(x["break_" + k][w:], delta[w:] > 0)
        assert x["near_" + k][:w].isna().all()
assert x.target_pct.isna().sum() == 1 and pd.isna(x.target_pct.iloc[-1])
for w in (20, 60):
    np.testing.assert_allclose(
        x[f"mom{w}"][w:], 100 * np.log(x.nifty / x.nifty.shift(w))[w:], atol=1e-10
    )
print("CSV, workbook, dictionary, indicators, sample and momentum checks passed.")
