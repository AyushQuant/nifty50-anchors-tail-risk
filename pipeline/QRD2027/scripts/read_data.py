import pandas as pd, numpy as np, json
from pathlib import Path


def series(s):
    a = json.loads(Path("data/raw/" + s + ".json").read_text())["chart"]["result"][0]
    return pd.DataFrame(
        a["indicators"]["quote"][0],
        index=pd.to_datetime(a["timestamp"], unit="s", utc=True)
        .tz_convert("Asia/Kolkata")
        .tz_localize(None)
        .normalize(),
    ).loc["2009":"2026-12-29"]


def vendor(s):
    x = sum(
        [
            json.loads(f.read_bytes())["data"]["candles"]
            for f in sorted(Path("data/raw").glob(s + "*.txt"))
        ],
        [],
    )
    return pd.DataFrame(
        [r[1:5] for r in x],
        index=pd.to_datetime([r[0][:10] for r in x]),
        columns=["open", "high", "low", "close"],
    ).sort_index()
