"""Scratch: are the 1899 spike counts clustered, or is it one value repeated?

Not used by any figure; kept only to try the idea.

Run: python analysis/try_kde_spike.py [slug ...]
"""
import gzip
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OLE_ZERO_MS = -2209161600000


def spike_count(slug: str) -> int:
    doc = json.load(gzip.open(ROOT / "data/raw" / slug / "features.json.gz", "rt", encoding="utf-8"))
    n = 0
    for f in doc["features"]:
        v = f.get("attributes", {}).get("instdate")
        if v is not None and int(v) == OLE_ZERO_MS:
            n += 1
    return n


if __name__ == "__main__":
    slugs = sys.argv[1:] or ["santa_monica"]
    by_layer = {s: spike_count(s) for s in slugs}
    print(by_layer)
    vals = np.array(list(by_layer.values()), dtype=float)
    if len(vals) < 2 or vals.std() == 0:
        print("need at least two layers with different counts for a KDE")
        raise SystemExit(0)
    x = np.linspace(vals.min(), vals.max(), 64)
    bw = 1.06 * vals.std(ddof=1) * len(vals) ** -0.2
    dens = np.exp(-0.5 * ((x[:, None] - vals[None, :]) / bw) ** 2).sum(1)
    dens /= len(vals) * bw * np.sqrt(2 * np.pi)
    for xi, di in zip(x[::8], dens[::8]):
        print(f"{xi:8.1f}  {di:8.4f}")
