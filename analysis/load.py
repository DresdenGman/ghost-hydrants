"""Load raw downloads into tidy tables. Dates stay raw (epoch ms) and are classified by ghostdates.classify."""
import gzip, json, os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")

# Integer / text columns that carry an installation year rather than a date
YEAR_FIELDS = {"installyear", "yearinstalled", "yearinstal", "ins_year", "year"}  # INSTALLDTS is a text note ("Spec 29-462"), not a year


def registry():
    return json.load(open(os.path.join(ROOT, "data", "catalog", "registry.json")))


def manifest():
    return json.load(open(os.path.join(RAW, "MANIFEST.json")))


def load_layer(slug):
    d = os.path.join(RAW, slug)
    p = os.path.join(d, "features.json.gz")
    if not os.path.exists(p):
        return None, None
    with gzip.open(p, "rt") as f:
        obj = json.load(f)
    meta = json.load(open(os.path.join(d, "layer.json")))
    return obj, meta


def field_types(meta):
    return {f["name"]: f["type"].replace("esriFieldType", "") for f in meta.get("fields", [])}


def point_xy(geom):
    """Return lon, lat for a point, or a polygon's mean vertex (good enough for small buffers)."""
    if not geom:
        return None, None
    if "x" in geom:
        return geom.get("x"), geom.get("y")
    rings = geom.get("rings") or geom.get("paths")
    if rings:
        pts = [p for r in rings for p in r]
        return sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    return None, None


def to_frame(slug):
    obj, meta = load_layer(slug)
    if obj is None:
        return None, None
    rows = []
    for ft in obj["features"]:
        a = dict(ft.get("attributes") or {})
        a["_lon"], a["_lat"] = point_xy(ft.get("geometry"))
        rows.append(a)
    df = pd.DataFrame(rows)
    df.insert(0, "_source", slug)
    return df, meta
