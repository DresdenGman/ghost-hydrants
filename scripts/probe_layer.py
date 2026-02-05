#!/usr/bin/env python3
"""Quick look at one downloaded layer: which fields look like dates, and what
values do they hold?

Usage: python scripts/probe_layer.py <slug> [field]
"""
import gzip
import json
import sys
from collections import Counter

DATEISH = ("date", "inst", "add", "last")


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    slug = sys.argv[1]
    doc = json.load(gzip.open(f"data/raw/{slug}/features.json.gz", "rt", encoding="utf-8"))
    feats = doc["features"]
    keys = sorted({k for f in feats for k in f.get("attributes", {})})
    dateish = [k for k in keys if any(t in k.lower() for t in DATEISH)]
    if len(sys.argv) > 2:
        dateish = [sys.argv[2]]
    print(f"{slug}: {len(feats)} features; date-like fields: {dateish}")
    for k in dateish:
        c = Counter(str(f["attributes"].get(k)) for f in feats)
        print(f"-- {k}: {len(c)} distinct values, top:")
        for v, n in c.most_common(5):
            print(f"   {v:>14}  {n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
