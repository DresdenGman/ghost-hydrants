"""Spatial and jurisdictional tests of where placeholder install dates sit.

1. Contingency tables: install-date class x city (spatial join to city boundaries) and
   x drinking-water system (State Water Board service areas); chi-square + Cramer's V.
2. Join-count test on k-nearest-neighbour weights (k=8) inside each source with a mix of
   placeholder and real dates: do placeholder hydrants sit next to each other more than a
   random relabelling would give? 9,999 permutations (esda.Join_Counts).
Writes results/contingency_*.csv and results/joincount.csv.
"""
import gzip, json, os, sys, warnings
import numpy as np, pandas as pd, geopandas as gpd
from scipy.stats import chi2_contingency
from shapely.geometry import shape
sys.path.insert(0, os.path.dirname(__file__))
from load import ROOT, RAW
warnings.filterwarnings("ignore")

GHOST = {"ole_1899_12_30", "unix_1970_01_01", "jan1_1900", "year_1899", "year_1900", "year_1970"}
OUT = os.path.join(ROOT, "results")


def esri_poly_to_gdf(slug):
    p = os.path.join(RAW, slug, "features.json.gz")
    if not os.path.exists(p):
        return None
    obj = json.load(gzip.open(p, "rt"))
    geoms, attrs = [], []
    for f in obj["features"]:
        g = f.get("geometry") or {}
        if not g.get("rings"):
            continue
        # Esri rings: outer rings clockwise, holes counter-clockwise; build via geojson multipolygon of rings
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        polys = [Polygon(r) for r in g["rings"] if len(r) >= 4]
        try:
            outer = [p for p in polys if not p.exterior.is_ccw]
            holes = [p for p in polys if p.exterior.is_ccw]
            geom = unary_union([p.buffer(0) for p in outer])
            for h in holes:
                geom = geom.difference(h.buffer(0))
        except Exception:  # noqa: BLE001
            geom = unary_union([p.buffer(0) for p in polys])
        geoms.append(geom); attrs.append(f.get("attributes") or {})
    return gpd.GeoDataFrame(attrs, geometry=geoms, crs=4326)


def cramers_v(tab):
    chi2, p, dof, _ = chi2_contingency(tab)
    n = tab.values.sum(); r, k = tab.shape
    return chi2, p, dof, (chi2 / (n * (min(r, k) - 1))) ** 0.5


def name_col(g, prefs):
    for c in prefs:
        if c in g.columns:
            return c
    return [c for c in g.columns if g[c].dtype == object and c != "geometry"][0]


def main():
    per = pd.read_parquet(os.path.join(OUT, "per_record.parquet"))
    per = per[per.install_class != "no_field"].dropna(subset=["lon", "lat"])
    per["ghost"] = per.install_class.isin(GHOST)
    per["cls3"] = np.where(per.install_class.isin({"ole_1899_12_30", "year_1899"}), "1899-12-30",
                  np.where(per.install_class.isin({"unix_1970_01_01", "year_1970"}), "1970-01-01",
                  np.where(per.install_class.isin({"jan1_1900", "year_1900"}), "1900-01-01",
                  np.where(per.install_class == "null", "null", "real date"))))
    pts = gpd.GeoDataFrame(per, geometry=gpd.points_from_xy(per.lon, per.lat), crs=4326)
    summary = {}
    for slug, prefs in [("bnd_cities", ["CITY_NAME", "CITY_LABEL", "NAME", "CITY"]),
                        ("bnd_cities_dpw", ["CITY_NAME", "CITY_LABEL", "NAME"]),
                        ("bnd_water_systems", ["WATER_SYSTEM_NAME", "WATER_SY_1", "SABL_NAME", "NAME"])]:
        g = esri_poly_to_gdf(slug)
        if g is None or g.empty:
            continue
        col = name_col(g, prefs)
        j = gpd.sjoin(pts, g[[col, "geometry"]], how="left", predicate="within")
        j = j[~j.index.duplicated()]
        j[col] = j[col].fillna("(outside / unincorporated)")
        tab = pd.crosstab(j[col], j.cls3)
        tab = tab[tab.sum(axis=1) >= 20]
        tab.to_csv(os.path.join(OUT, f"contingency_{slug}.csv"))
        keep = tab.loc[:, (tab.sum() > 0)]
        chi2, p, dof, v = cramers_v(keep)
        summary[slug] = {"name_field": col, "rows": int(keep.shape[0]), "cols": list(keep.columns),
                         "n": int(keep.values.sum()), "chi2": float(chi2), "dof": int(dof), "p": float(p), "cramers_v": float(v)}
        print(slug, summary[slug]); print(tab.to_string())
    # join counts
    from libpysal.weights import KNN
    from esda.join_counts import Join_Counts
    jc_rows = []
    for src, s in pts.groupby("source"):
        s = s[s.cls3 != "null"]
        k = int(s.ghost.sum())
        if k < 5 or k > len(s) - 5:
            continue
        xy = s.to_crs(3310)
        coords = np.column_stack([xy.geometry.x, xy.geometry.y])
        w = KNN.from_array(coords, k=8); w.transform = "b"
        jc = Join_Counts(s.ghost.astype(int).values, w, permutations=9999)
        jc_rows.append({"source": src, "n": len(s), "n_placeholder": k, "BB_observed": jc.bb, "BB_expected_perm": float(np.mean(jc.sim_bb)),
                        "p_sim_bb": jc.p_sim_bb, "BW_observed": jc.bw, "BW_expected_perm": float(np.mean(jc.sim_bw)), "p_sim_bw": jc.p_sim_bw})
    jcdf = pd.DataFrame(jc_rows)
    jcdf.to_csv(os.path.join(OUT, "joincount.csv"), index=False)
    print(jcdf.to_string())
    json.dump(summary, open(os.path.join(OUT, "contingency_summary.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
