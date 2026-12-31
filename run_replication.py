"""Reproduce association, matched quantile forecasts, loss bounds, and figures."""
from pathlib import Path
import argparse, hashlib, subprocess, sys

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--master", type=Path, default=ROOT/"data/master_with_ovi.csv")
parser.add_argument("--benchmarks", type=Path, default=ROOT/"data/archived_benchmarks.csv")
args = parser.parse_args()
args.master = args.master.resolve()
args.benchmarks = args.benchmarks.resolve()
for p in (args.master, args.benchmarks):
    if not p.is_file():
        parser.error(f"Missing input: {p}. See data/README.md.")
    print(p.name, hashlib.sha256(p.read_bytes()).hexdigest(), flush=True)
for script, inputs in [
    ("association/association.py", [args.master]),
    ("forecast/forecast_ovi.py", [args.master,args.benchmarks]),
    ("h3/noninferiority.py", [ROOT/"forecast/forecasts.csv"]),
    ("make_figures.py", [args.master]),
]:
    subprocess.run([sys.executable, str(ROOT/script), *map(str,inputs)], cwd=ROOT, check=True)
print("Replication complete; see association/, forecast/, h3/, and figures/.")
