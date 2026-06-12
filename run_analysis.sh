#!/usr/bin/env bash
# Re-runs every analysis step on the files already in data/raw (no network needed).
set -euo pipefail
cd "$(dirname "$0")"
python3 analysis/fingerprint.py
python3 analysis/lineage.py
python3 analysis/spatial.py
python3 analysis/hidden_years.py
python3 analysis/sample_field.py
python3 analysis/figures.py
python3 analysis/figures_more.py
python3 analysis/animations.py
