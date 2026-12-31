from forecast import *
from qr import exact

d = x[x.split.isin(["train", "validation"])]
n = len(d)
y = d.target_pct.values
rng = np.random.default_rng(2027)
samples = (
    (rng.integers(n, size=(499, (n + 19) // 20, 1)) + np.arange(20)) % n
).reshape(499, -1)[:, :n]
rows = []
issues = []
checks = []
for t in levels:
    for code in ["C", "H", "D", "DH"]:
        cols = models["main"][code]
        X = d[cols].values
        b, _ = fit(X, y, t)
        check = exact(X, y, t)
        delta = abs(b - check).max()
        checks.append([code, t, delta])
        assert delta < 0.001, (b, check)
        draws = []
        for i, idx in enumerate(samples):
            try:
                draws.append(fit(X[idx], y[idx], t)[0])
            except Exception as e:
                issues.append([code, t, i, repr(e)])
        lo, hi = np.quantile(draws, [0.025, 0.975], axis=0)
        for j, c in enumerate(cols):
            rows.append([code, t, c, b[j], lo[j], hi[j], len(draws)])
        print(t, code, delta, len(draws), flush=True)
pd.DataFrame(
    rows, columns="model tau term estimate ci_low ci_high successful".split()
).to_csv(T / "03_coefficients.csv", index=False)
pd.DataFrame(issues, columns="model tau replicate error".split()).to_csv(
    F / "bootstrap_failures.csv", index=False
)
pd.DataFrame(checks, columns="model tau max_abs_difference_HiGHS".split()).to_csv(
    F / "solver_check.csv", index=False
)
