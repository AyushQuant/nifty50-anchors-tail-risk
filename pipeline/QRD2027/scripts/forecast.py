import pandas as pd, numpy as np
from pathlib import Path
from scipy.stats import t as student
from qr import fit
from arch import arch_model

R = Path("empirical")
F = R / "forecasts"
T = R / "tables"
x = (
    pd.read_csv("data/processed/master_dataset.csv", parse_dates=["date", "next_date"])
    .query("eligible252==1")
    .reset_index(drop=True)
)
assert (x.next_date.iloc[:-1].values == x.date.iloc[1:].values).all()
x["split"] = np.select(
    [
        x.next_date.dt.year < 2011,
        x.next_date.dt.year < 2020,
        x.next_date.dt.year < 2023,
    ],
    ["early", "train", "validation"],
    "test",
)
assert x.groupby("split").size().to_dict() == dict(
    early=242, train=2226, validation=748, test=989
)
x["constant"] = 1.0
for label, w in [("tight", 0.005), ("wide", 0.02)]:
    x[label] = x.log_high252.between(-w, 0).astype(float)
assert (x.near_high252 == x.log_high252.between(-0.01, 0)).all()
controls = ["constant", "return_pct", "hv20", "vix", "mom20", "mom60"]
models = {}
for variant in ["main", "tight", "wide", "w200", "w300", "long", "noVIX"]:
    w = variant[1:] if variant in ["w200", "w300"] else "252"
    for low in [False, True]:
        c = [v for v in controls if v != "vix" or variant != "noVIX"] + (
            ["break_low" + w] if low else []
        )
        high = variant if variant in ["tight", "wide"] else "near_high" + w
        key = variant + ("_LB" if low else "")
        d = c + ["log_high" + w]
        models[key] = {"C": c, "H": c + [high], "D": d, "DH": d + [high]}
        if variant == "main":
            for name in ["H", "DH"]:
                models[key][name + "L"] = models[key][name] + ["near_low252"]
levels = [0.05, 0.10]


def run():
    import json

    (R / "parameters.json").write_text(
        json.dumps(
            dict(
                models=models,
                quantiles=levels,
                fit="monthly expanding by target",
                widths={"tight": 0.005, "default": 0.01, "wide": 0.02},
                bootstrap=[499, 20, 2027],
                HAC_lags=10,
            ),
            indent=2,
        )
    )
    params = []
    errors = []
    daily = []
    for month, z in x[x.next_date.dt.year >= 2020].groupby(
        x.next_date.dt.to_period("M")
    ):
        j = z.index[0]
        assert x.next_date[j - 1] == z.date.iloc[0]
        a = x.index[x.split == "train"][0]
        y = x.target_pct.to_numpy()
        train = y[a:j]
        meta = z[
            ["date", "next_date", "target_pct", "split", "near_high252", "near_low252"]
        ].copy()
        meta["cutoff"] = x.next_date[j - 1]
        meta["n_train"] = len(train)
        base = dict(month=str(month), cutoff=x.next_date[j - 1])
        try:
            g = arch_model(
                train, mean="Constant", vol="GARCH", p=1, q=1, dist="t", rescale=False
            ).fit(disp="off", options={"maxiter": 1500})
            if g.convergence_flag:
                raise ArithmeticError(g.optimization_result.message)
            mu, om, al, be, nu = g.params
            var = g.conditional_volatility[-1] ** 2
            sig = []
            for i in z.index:
                var = om + al * (y[i - 1] - mu) ** 2 + be * var
                sig.append(np.sqrt(var))
            assert np.isclose(
                sig[0] ** 2, g.forecast(horizon=1, reindex=False).variance.iloc[-1, 0]
            )
            params.append(dict(**base, model="GARCH", **g.params.to_dict()))
        except Exception as e:
            sig = None
            errors.append(dict(**base, model="GARCH", error=repr(e)))
        for t in levels:
            frame = meta.copy()
            frame["tau"] = t
            frame["HS"] = np.quantile(train, t)
            frame["GARCH"] = (
                mu + np.array(sig) * student.ppf(t, nu) * np.sqrt((nu - 2) / nu)
                if sig is not None
                else np.nan
            )
            cache = {}
            for key, spec in models.items():
                start = 0 if key.startswith("long") else a
                for code, cols in spec.items():
                    name = key + "_" + code
                    index = (start, tuple(cols))
                    if index not in cache:
                        X = x[cols].values
                        try:
                            b, solver = fit(X[start:j], y[start:j], t)
                            cache[index] = X[z.index] @ b, b, solver
                        except Exception as e:
                            errors.append(
                                dict(**base, model=name, tau=t, error=repr(e))
                            )
                            cache[index] = np.nan, None, "failed"
                    frame[name], b, solver = cache[index]
                    if b is not None:
                        params.append(
                            dict(
                                **base,
                                model=name,
                                tau=t,
                                solver=solver,
                                n=j - start,
                                **dict(zip(cols, b))
                            )
                        )
            daily.append(frame)
        print(month, len(errors), flush=True)
    pd.DataFrame(params).to_csv(F / "monthly_parameters.csv", index=False)
    pd.DataFrame(errors, columns=["month", "cutoff", "model", "tau", "error"]).to_csv(
        F / "failures.csv", index=False
    )
    pd.concat(daily).sort_values(["tau", "next_date"]).to_csv(
        F / "daily.csv", index=False
    )


if __name__ == "__main__":
    run()
