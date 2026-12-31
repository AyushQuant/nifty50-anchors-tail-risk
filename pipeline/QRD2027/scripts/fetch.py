"""Check cached source bytes. Download only missing files on explicit request."""

import hashlib, io, zipfile, csv, sys, time
from pathlib import Path
import httpx

raw = Path("data/raw")
raw.mkdir(exist_ok=True, parents=True)
for row in csv.DictReader(open("documentation/sources.csv")):
    f = raw / row["filename"]
    if not f.exists() and "--download" in sys.argv:
        time.sleep(1)
        r = httpx.get(
            row["url"],
            headers={"User-Agent": "Mozilla/5.0"},
            follow_redirects=True,
            timeout=30,
        )
        r.raise_for_status()
        data = r.content
        if f.suffix == ".pr":
            z = zipfile.ZipFile(io.BytesIO(data))
            name = row["url"].split("/")[-1].lower().replace(".zip", ".csv")
            data = b"\n".join(
                z.read(next(n for n in z.namelist() if n.lower() == name)).splitlines()[
                    :18
                ]
            )
        if hashlib.sha256(data).hexdigest() != row["sha256"]:
            raise ValueError(f"Source changed, review separately: {f}")
        f.write_bytes(data)
    if hashlib.sha256(f.read_bytes()).hexdigest() != row["sha256"]:
        raise ValueError(f)
print("Cached file checksums match.")
