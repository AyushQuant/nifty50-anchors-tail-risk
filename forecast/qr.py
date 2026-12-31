"""Box-constrained dual QR. Predictor-corrector steps with explicit optimality checks."""

import numpy as np
from scipy.optimize import linprog


def solve(X, y, t):
    n, k = X.shape
    u = np.full(n, 1 - t)
    v = 1 - u
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    r = y - X @ b
    l = np.maximum(-r, 0.1)
    h = np.maximum(r, 0.1)
    for i in range(70):
        gap = u @ l + v @ h
        if gap < 1e-7:
            penalty = np.maximum(t * r, (t - 1) * r).sum()
            if (
                abs(penalty - y @ (u - (1 - t))) < 1e-5
                and np.max(abs(X.T @ (u - (1 - t)))) < 1e-6
            ):
                return b
            break
        d = 1 / (l / u + h / v)
        W = X.T * d
        A = W @ X
        err = X.T @ (u - (1 - t))

        def step(a, c):
            z = r + a / u - c / v
            db = np.linalg.solve(A, W @ z + err)
            du = d * (z - X @ db)
            dl = (a - l * du) / u - l
            dh = (c + h * du) / v - h
            s = 1 / max(
                1.0, (-du / u).max(), (du / v).max(), (-dl / l).max(), (-dh / h).max()
            )
            return db, du, dl, dh, s

        db, du, dl, dh, s = step(0.0, 0.0)
        mu = (
            (((u + s * du) @ (l + s * dl) + (v - s * du) @ (h + s * dh)) / gap) ** 3
            * gap
            / (2 * n)
        )
        db, du, dl, dh, s = step(mu - du * dl, mu + du * dh)
        s *= 0.9995
        b += s * db
        u += s * du
        v -= s * du
        l += s * dl
        h += s * dh
        r = y - X @ b
    raise ArithmeticError("duality tolerance")


def exact(X, y, t):
    res = linprog(
        -y, A_eq=X.T, b_eq=X.sum(0) * (1 - t), bounds=(0, 1), method="highs-ds"
    )
    if not res.success:
        raise ArithmeticError(res.message)
    return -res.eqlin.marginals


def fit(X, y, t):
    scale = np.sqrt(np.mean(X**2, axis=0))
    if np.any(scale == 0):
        raise ArithmeticError("zero column")
    Z = X / scale
    try:
        return solve(Z, y, t) / scale, "IPM"
    except (ArithmeticError, np.linalg.LinAlgError):
        return exact(Z, y, t) / scale, "HiGHS"
