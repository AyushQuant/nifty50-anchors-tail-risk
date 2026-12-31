"""Independent daily reconstruction. Reads local ZIP bytes only, never the target."""

import csv, hashlib, io, json, math, time, sys, zipfile
from pathlib import Path
from datetime import date, datetime
from collections import Counter

root = Path("archive")
dest = Path("checks")
dest.mkdir(exist_ok=True)


def verify(path):
    day = date.fromisoformat(path.stem)
    data = path.read_bytes()
    results = dict(
        date=path.stem, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data)
    )
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            (name,) = [n for n in z.namelist() if n.lower().endswith(".csv")]
            payload = z.read(name)
        # Limit parsing to NIFTY rows, then confirm the exact ticker.
        lines = payload.splitlines()
        header = lines[0].decode("utf-8-sig")
        legacy = "INSTRUMENT" in header
        results.update(
            schema=hashlib.sha256(header.encode()).hexdigest()[:12], member=name
        )
        rows = csv.DictReader(
            (s.decode("utf-8-sig") for s in lines[1:] if b"NIFTY" in s),
            fieldnames=next(csv.reader([header])),
        )
        fut = {}
        opt = {}
        lots = set()
        for row in rows:

            def get(old, new):
                return row[old if legacy else new].strip()

            if get("SYMBOL", "TckrSymb") != "NIFTY":
                continue
            kind = get("INSTRUMENT", "FinInstrmTp")
            if kind not in ["OPTIDX", "FUTIDX", "IDO", "IDF"]:
                continue

            def stamp(t):
                return (
                    datetime.strptime(
                        t, "%d-%b-%Y" if len(t.split("-")[-1]) == 4 else "%d-%b-%y"
                    ).date()
                    if legacy
                    else date.fromisoformat(t)
                )

            assert stamp(get("TIMESTAMP", "TradDt")) == day, "wrong session"
            e = stamp(get("EXPIRY_DT", "XpryDt"))
            vol = float(get("CONTRACTS", "TtlTradgVol"))
            assert vol >= 0 and vol.is_integer(), "noninteger or negative volume"
            if kind in ["FUTIDX", "IDF"]:
                assert e not in fut, "repeated expiry"
                fut[e] = (float(get("CLOSE", "ClsPric") or "nan"), int(vol))
            else:
                key = (
                    e,
                    get("OPTION_TYP", "OptnTp"),
                    float(get("STRIKE_PR", "StrkPric")),
                )
                assert key not in opt, "repeated series"
                opt[key] = (int(vol), row.get("NewBrdLotQty", "").strip())
        valid = [
            e
            for e, (p, v) in fut.items()
            if v > 0 and math.isfinite(p) and p > 0 and 10 <= (e - day).days <= 50
        ]
        valid.sort(key=lambda e: (abs((e - day).days - 30), e))
        results.update(
            eligible_count=len(valid),
            eligible_expiries="|".join(map(str, valid)),
            option_rows=len(opt),
            total_option_volume=sum(v for v, _ in opt.values()),
        )
        if not valid:
            raise ValueError("no eligible future")
        expiry = valid[0]
        price, qty = fut[expiry]
        results.update(
            expiry=str(expiry),
            dte=(expiry - day).days,
            futures_close=price,
            futures_volume=qty,
            tie=len(valid) > 1 and (valid[0] - day).days + (valid[1] - day).days == 60,
        )
        series = [(s, k, v, l) for (e, s, k), (v, l) in opt.items() if e == expiry]
        results.update(
            same_expiry_volume=sum(v for s, k, v, l in series),
            lot_sizes="|".join(sorted({l for s, k, v, l in series if l})),
        )
        for side, tag, lo, hi in [
            ("PE", "put", -0.05, -0.01),
            ("CE", "call", 0.01, 0.05),
        ]:
            wing = [
                (k, v)
                for s, k, v, l in series
                if s == side and price * math.exp(lo) <= k <= price * math.exp(hi)
            ]
            total = sum(v for k, v in wing)
            results[tag + "_volume"] = total
            results[tag + "_listed"] = len(wing)
            results[tag + "_active"] = sum(v > 0 for k, v in wing)
            results[tag + "_top_share"] = (
                max(v for k, v in wing) / total if total else None
            )
        if min(results["put_volume"], results["call_volume"]) == 0:
            raise ValueError("empty wing")
        results["ovi"] = math.log(results["put_volume"]) - math.log(
            results["call_volume"]
        )
        results["check"] = "ok"
    except Exception as exc:
        results["check"] = repr(exc)
    return results


if __name__ == "__main__":
    while True:
        for f in sorted((root / "raw").glob("*.zip")):
            out = dest / (f.stem + ".json")
            if out.exists() and "--fresh" not in sys.argv:
                continue
            if "--watch" in sys.argv and time.time() - f.stat().st_mtime < 3:
                continue
            out.write_text(json.dumps(verify(f)))
        if "--watch" not in sys.argv or (root / "full_features.csv").exists():
            break
        time.sleep(12)
