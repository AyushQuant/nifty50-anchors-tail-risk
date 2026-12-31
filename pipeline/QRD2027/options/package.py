"""Build a compact replication package and a separate raw ZIP without recompression."""

from pathlib import Path
import zipfile, hashlib, csv

assert Path("archive/full_features.csv").exists()
root = Path("..").resolve()
workspace = root.parent


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def pack(paths, label, method):
    target = workspace / ("QRD2027_OVI_" + label + ".zip")
    with zipfile.ZipFile(target, "w", compression=method, allowZip64=True) as z:
        for p in paths:
            z.write(p, str(p.resolve().relative_to(workspace)))
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
    print(label, len(paths), target.stat().st_size, flush=True)
    return target


raw = sorted(Path("archive/raw").glob("*.zip"))
assert len(raw) == sum(
    bool(r["sha256"]) for r in csv.DictReader(open("source_ledger.csv"))
)
r = pack(raw, "raw", zipfile.ZIP_STORED)
paths = [
    p
    for p in sorted(Path(".").rglob("*"))
    if p.is_file()
    and not set(p.parts).intersection(
        {"checks", "raw", "__pycache__", ".git", "checksums.txt"}
    )
]
paths.extend(
    [root / "data/processed" / n for n in ["master_dataset.csv", "data_dictionary.csv"]]
)
paths.extend(
    [root / "documentation" / n for n in ["sources.csv", "data_quality_report.md"]]
)
a = pack(paths, "research", zipfile.ZIP_DEFLATED)
(workspace / "QRD2027_OVI_checksums.txt").write_text(
    "".join(digest(p) + "  " + p.name + "\n" for p in [a, r])
)
