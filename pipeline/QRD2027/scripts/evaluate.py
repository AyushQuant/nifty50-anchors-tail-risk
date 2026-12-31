from forecast import *
from scipy.stats import chi2, norm, jarque_bera
from scipy.special import xlogy
from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch
from statsmodels.tsa.stattools import adfuller
from statsmodels.stats.outliers_influence import variance_inflation_factor


def save(rows, name):
    pd.DataFrame(rows).to_csv(T / (name + ".csv"), index=False)


def tests(y, q, t):
    h = (y < q).astype(int)
    n = len(h)
    p = h.mean()

    def ll(a, b):
        return xlogy(a, a / (a + b)) + xlogy(b, b / (a + b)) if a + b else 0.0

    uc = 2 * (
        ll(h.sum(), n - h.sum()) - h.sum() * np.log(t) - (n - h.sum()) * np.log1p(-t)
    )
    a, b, c, d = np.bincount(2 * h[:-1] + h[1:], minlength=4)
    ind = 2 * (ll(a, b) + ll(c, d) - ll(a + c, b + d))
    m = h - t
    Z = np.column_stack(
        [np.ones(n - 4), q[4:]] + [m[4 - i : n - i] for i in range(1, 5)]
    )
    dq = np.sum((Z @ np.linalg.lstsq(Z, m[4:], rcond=None)[0]) ** 2) / (t * (1 - t))
    return dict(
        hits=h.sum(),
        rate=p,
        expected=n * t,
        n00=a,
        n01=b,
        n10=c,
        n11=d,
        LRuc=uc,
        p_uc=chi2.sf(uc, 1),
        LRind=ind,
        p_ind=chi2.sf(ind, 1),
        LRcc=uc + ind,
        p_cc=chi2.sf(uc + ind, 2),
        DQ=dq,
        p_dq=chi2.sf(dq, np.linalg.matrix_rank(Z)),
    )


def hac(d):
    n = len(d)
    avg = d.mean()
    e = d - avg
    se = (
        np.sqrt(
            max(
                0,
                e @ e + 2 * sum((1 - j / 11) * (e[j:] @ e[:-j]) for j in range(1, 11)),
            )
        )
        / n
    )
    return dict(
        delta=avg,
        se=se,
        lower=avg - 1.96 * se,
        upper=avg + 1.96 * se,
        p=2 * norm.sf(abs(avg) / se) if se else np.nan,
    )


def stats():
    rows = []
    diag = []
    for label, sub in [
        ("primary", x[x.split != "early"]),
        ("development", x[x.split.isin(["train", "validation"])]),
        *x.groupby("split"),
    ]:
        for col in [
            "target_pct",
            *controls[1:],
            "log_high252",
            "near_high252",
            "near_low252",
            "break_high252",
            "break_low252",
        ]:
            v = sub[col]
            rows.append(
                dict(
                    split=label,
                    first=sub.next_date.min(),
                    last=sub.next_date.max(),
                    field=col,
                    n=len(v),
                    mean=v.mean(),
                    sd=v.std(),
                    min=v.min(),
                    q05=v.quantile(0.05),
                    median=v.median(),
                    max=v.max(),
                    skew=v.skew(),
                    excess_kurt=v.kurt(),
                    events=v.sum() if col.startswith(("near", "break")) else np.nan,
                )
            )
        if label != "development":
            continue
        y = sub.target_pct

        def record(test, field, s, p, lag=None):
            diag.append(dict(test=test, field=field, statistic=s, p=p, lag=lag))

        record("Jarque-Bera", "target_pct", *jarque_bera(y))
        record("ARCH LM", "target_pct", *het_arch(y, nlags=10)[:2], 10)
        for k, z in [("returns", y), ("squared returns", y**2)]:
            record("Ljung-Box", k, *acorr_ljungbox(z, lags=[10]).iloc[0], 10)
        cols = models["main"]["DH"]
        for j, k in enumerate(cols[1:], 1):
            record("VIF", k, variance_inflation_factor(sub[cols].values, j), None)
        for k in ["target_pct", "hv20", "vix", "log_high252"]:
            record("ADF intercept AIC", k, *adfuller(sub[k])[:3])
    save(rows, "01_sample")
    save(diag, "02_diagnostics")


def evaluate():
    stats()
    df = pd.read_csv(F / "daily.csv")
    assert (df.cutoff <= df.date).all() and (df.date < df.next_date).all()
    scores = []
    pairs = []
    lossrows = []
    for (split, t), s in df.groupby(["split", "tau"]):
        ref = x[x.split == split]
        assert s.next_date.tolist() == ref.next_date.dt.strftime("%Y-%m-%d").tolist()
        np.testing.assert_allclose(s.target_pct, ref.target_pct)
        y = s.target_pct.values
        L = {}
        for model in s.columns[s.columns.get_loc("HS") :]:
            q = s[model].values
            if not np.isfinite(q).all():
                raise ValueError("Incomplete forecasts " + model)
            L[model] = np.maximum(t * (y - q), (t - 1) * (y - q))
            scores.append(
                dict(
                    split=split,
                    tau=t,
                    model=model,
                    n=len(y),
                    loss=L[model].mean(),
                    mean_q=q.mean(),
                    **tests(y, q, t)
                )
            )
        lossrows.append(
            pd.concat(
                [s[["split", "tau", "next_date"]], pd.DataFrame(L, index=s.index)],
                axis=1,
            )
        )
        for variant, spec in models.items():
            for c, h in [("C", "H"), ("D", "DH"), ("H", "HL"), ("DH", "DHL")]:
                if h not in spec:
                    continue
                i = variant + "_" + c
                j = variant + "_" + h
                diff = L[j] - L[i]
                mask = s.near_high252.values == 1
                pairs.append(
                    dict(
                        split=split,
                        tau=t,
                        variant=variant,
                        base=c,
                        aug=h,
                        n=len(y),
                        base_loss=L[i].mean(),
                        aug_loss=L[j].mean(),
                        change_pct=100 * diff.mean() / L[i].mean(),
                        **hac(diff),
                        near252_delta=diff[mask].mean(),
                        other_delta=diff[~mask].mean()
                    )
                )
    pd.concat(lossrows).to_csv(F / "losses.csv", index=False)
    scores = pd.DataFrame(scores)
    pairs = pd.DataFrame(pairs)
    save(scores, "all_backtests")
    save(
        scores[
            scores.model.isin(["HS", "GARCH", "main_C", "main_H", "main_D", "main_DH"])
        ],
        "04_backtests",
    )
    save(pairs.query("variant=='main' and base in ['C','D']"), "05_nested")
    save(pairs, "06_robustness")


if __name__ == "__main__":
    evaluate()
