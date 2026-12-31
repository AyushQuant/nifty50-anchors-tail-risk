"""Run one official overlap check with the stored legacy ZIP and one UDiFF file."""

from pathlib import Path
import hashlib, io, zipfile, json, urllib.request
import pandas as pd
from collect_options import url_for, UA
from pilot.format_overlap_check import check

ledger = pd.read_csv("archive/full_audit.csv")
if (
    len(ledger) != 3963
    or ledger.error.fillna("").str.contains("403|429").any()
    or ledger.status.eq("not_attempted").any()
):
    raise SystemExit("Incomplete collection or access restriction. No network calls.")
root = Path("archive")
ref = json.loads(Path("pilot/format_overlap_results.json").read_text())
day = "2024-07-05"
data = {}
meta = {}
for modern, name in [(False, "legacy"), (True, "udiff")]:
    url = url_for(day, modern)
    assert url == ref[name]["url"]
    fn = root / "overlap_2024-07-05.zip" if modern else root / "raw" / (day + ".zip")
    if not fn.exists():
        if not modern:
            raise RuntimeError("legacy raw file unavailable")
        with urllib.request.urlopen(
            urllib.request.Request(url, headers={"User-Agent": UA}), timeout=25
        ) as resp:
            raw = resp.read()
        fn.write_bytes(raw)
    raw = fn.read_bytes()
    meta[name] = dict(url=url, sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None
        data[name] = pd.read_csv(z.open(z.namelist()[0]), low_memory=False)
meta["checks"] = check(data["legacy"], data["udiff"])
meta["matches_pilot"] = meta == ref
Path("tables/format_overlap.json").write_text(json.dumps(meta, indent=2))
print(meta)
