"""Reparse failed, cached archives only. Preserve original collection audit."""

from collect_options import parse
from pathlib import Path
import hashlib, pandas as pd


def recover(a, master):
    a = a.copy()
    a["initial_status"] = a.status
    a["initial_error"] = a.error
    a["reparsed"] = False
    prices = master.set_index("date").nifty
    for i in a.index[a.sha256.notna() & a.status.ne("ok")]:
        day = a.at[i, "date"]
        payload = Path("archive/raw", day + ".zip").read_bytes()
        assert hashlib.sha256(payload).hexdigest() == a.at[i, "sha256"]
        try:
            d = parse(day, payload, prices[day])
        except Exception as exc:
            a.at[i, "error"] = repr(exc)
            continue
        for k, v in d.items():
            a.at[i, k] = v
        a.at[i, "reparsed"] = True
        a.at[i, "status"] = "ok"
        a.at[i, "error"] = None
    return a
