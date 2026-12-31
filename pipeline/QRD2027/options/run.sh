#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p figures tables
python check_raw.py --fresh
python build.py
python overlap.py
python figures.py
