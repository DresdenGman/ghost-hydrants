"""Where do placeholder dates sit? Boundaries, attributes and spatial clustering.

Main set = one current layer per agency inside LA County (no duplicate copies):
  santa_monica, pasadena_whydrant, monrovia, alhambra, west_covina_mark43, lacdpw_sma_hydrants, sgvwc_fuscoe.
  (pasadena_firegis is an older copy of the Pasadena hydrants and malibu_wesesa a consultant copy
   overlapping the County Waterworks layer; both are tested on their own, never pooled.)

1. Contingency tables of placeholder class x city and x drinking-water system (chi-square, Cramer's V).
2. Inside single layers, placeholder vs other by water system, pressure zone or record attributes.
3. Join-count tests on 8-nearest-neighbour weights, 9,999 permutations, for each layer that mixes
   placeholder and non-placeholder records: are flagged hydrants next to each other more often
   than a random relabelling of the same points would give?
Writes results/contingency_*.csv, results/within_layer_tests.json, results/joincount.csv,
results/spatial_summary.json and results/points_classified.parquet (used by the figures).
"""
import gzip, json, os, sys, warnings
import numpy as np, pandas as pd, geopandas as gpd
from scipy.stats import chi2_contingency
from shapely.geometry import Polygon
from shapely.ops import unary_union
sys.path.insert(0, os.path.dirname(__file__))
from load import ROOT, RAW, to_frame
from ghostdates import classify
warnings.filterwarnings("ignore")

OUT = os.path.join(ROOT, "results")
MAIN = ["santa_monica", "pasadena_whydrant", "monrovia", "alhambra", "west_covina_mark43", "lacdpw_sma_hydrants", "sgvwc_fuscoe"]
CLASS_ORDER = ["1899-12-30", "1970-01-01", "2999 / 9999 sentinel", "install date empty", "no placeholder"]


def esri_polys(slug):
    obj = json.load(gzip.open(os.path.join(RAW, slug, "features.json.gz"), "rt"))
    geoms, attrs = [], []
    for f in obj["features"]:
        rings = (f.get("geometry") or {}).get("rings")
        if not rings:
            continue
        polys = [Polygon(r) for r in rings if len(r) >= 4]
        outer = [q.buffer(0) for q in polys if not q.exterior.is_ccw]  # Esri: outer rings clockwise
        holes = [q.buffer(0) for q in polys if q.exterior.is_ccw]
        g = unary_union(outer or [q.buffer(0) for q in polys])
        for h in holes:
            g = g.difference(h)
        geoms.append(g); attrs.append(f.get("attributes") or {})
    return gpd.GeoDataFrame(attrs, geometry=geoms, crs=4326)


def cramers_v(tab):
    tab = tab.loc[tab.sum(axis=1) > 0, tab.sum(axis=0) > 0]
    chi2, p, dof, _ = chi2_contingency(tab)
    n = tab.values.sum(); r, k = tab.shape
    return {"chi2": round(float(chi2), 2), "dof": int(dof), "p": float(p), "n": int(n),
            "cramers_v": round(float((chi2 / (n * (min(r, k) - 1))) ** 0.5), 3)}


def label(r):
    if r.f_1899:
        return "1899-12-30"
    if r.f_1970:
        return "1970-01-01"
    if r.f_future or r.f_9999:
        return "2999 / 9999 sentinel"
    if r.install_class == "null":
        return "install date empty"
    return "no placeholder"


def joincount(gdf, flag, k=8, perms=9999, seed=12345):
    from libpysal.weights import KNN
    from esda.join_counts import Join_Counts
    xy = gdf.to_crs(3310)
    coords = np.column_stack([xy.geometry.x, xy.geometry.y])
    coords = coords + np.random.default_rng(1).normal(0, 0.01, coords.shape)  # break ties of stacked points
    w = KNN.from_array(coords, k=k); w.transform = "b"
    np.random.seed(seed)
    jc = Join_Counts(np.asarray(flag).astype(int), w, permutations=perms)
    return {"n": int(len(flag)), "n_flagged": int(np.sum(flag)), "BB_observed": float(jc.bb),
            "BB_mean_under_permutation": round(float(np.mean(jc.sim_bb)), 1), "BB_ratio": round(float(jc.bb / np.mean(jc.sim_bb)), 2),
            "p_sim_BB": float(jc.p_sim_bb), "permutations": perms, "k": k}


def main():
    per = pd.read_parquet(os.path.join(OUT, "per_record.parquet")).dropna(subset=["lon", "lat"])
    per["cls"] = per.apply(label, axis=1)
    pts = gpd.GeoDataFrame(per, geometry=gpd.points_from_xy(per.lon, per.lat), crs=4326)
    cities = esri_polys("bnd_cities"); water = esri_polys("bnd_water_systems")
    for g, col in [(cities, "CITY_NAME"), (water, "WATER_SYSTEM_NAME")]:
        pts = gpd.sjoin(pts, g[[col, "geometry"]], how="left", predicate="within").drop(columns="index_right")
        pts = pts[~pts.index.duplicated()]
    pts["CITY_NAME"] = pts.CITY_NAME.fillna("(outside city polygons)")
    pts["WATER_SYSTEM_NAME"] = pts.WATER_SYSTEM_NAME.fillna("(no water-system polygon)")
    pd.DataFrame(pts.drop(columns="geometry")).to_parquet(os.path.join(OUT, "points_classified.parquet"), index=False)

    summary = {}
    main_pts = pts[pts.source.isin(MAIN)]
    for col, tag in [("CITY_NAME", "city"), ("WATER_SYSTEM_NAME", "water_system"), ("source", "layer")]:
        tab = pd.crosstab(main_pts[col], main_pts.cls).reindex(columns=CLASS_ORDER, fill_value=0)
        tab = tab[tab.sum(axis=1) >= 20]
        tab.to_csv(os.path.join(OUT, f"contingency_{tag}.csv"))
        summary[f"contingency_{tag}"] = cramers_v(tab)
        print(tag, summary[f"contingency_{tag}"]); print(tab.to_string())

    within = []

    def test(name, d, col, flagcol):
        t = pd.crosstab(d[col].fillna("(blank)").astype(str).str.strip().replace("", "(blank)"), d[flagcol])
        t = t[t.sum(axis=1) >= 10]
        r = cramers_v(t); r.update({"test": name, "grouping": col, "table": t.to_dict(orient="index")})
        within.append(r); print("\n" + name, {k: r[k] for k in ("chi2", "dof", "p", "cramers_v", "n")}); print(t.to_string())

    wc = pts[pts.source == "west_covina_mark43"].copy(); wc["install_empty"] = wc.install_class == "null"
    test("West Covina layer: install date empty, by water system", wc, "WATER_SYSTEM_NAME", "install_empty")
    test("West Covina layer: install date empty, by city", wc, "CITY_NAME", "install_empty")
    mon, _ = to_frame("monrovia")
    mon["last_exercised"] = np.where(mon.LastExercised.map(classify) == "ole_1899_12_30", "1899-12-30", "empty")
    test("Monrovia layer: LastExercised 1899-12-30 vs empty, by pressure zone", mon, "Pres_Zone", "last_exercised")
    al, _ = to_frame("alhambra")
    al["checked_1899"] = al.CHECKED.map(classify) == "ole_1899_12_30"
    al["size0_and_blank_city"] = (al.SIZE.fillna(0) == 0) & (al.CITY.fillna("").str.strip() == "")
    test("Alhambra layer: CHECKED 1899-12-30 vs stub record (size 0 and blank city)", al, "size0_and_blank_city", "checked_1899")
    sm, _ = to_frame("santa_monica")
    sm["instdate_1899"] = sm.instdate.map(classify) == "ole_1899_12_30"
    test("Santa Monica layer: instdate 1899-12-30, by manufacturer", sm, "manufacturer", "instdate_1899")
    json.dump(within, open(os.path.join(OUT, "within_layer_tests.json"), "w"), indent=1, default=str)

    rows = []
    specs = [("santa_monica", "real install date (not 1899-12-30)", lambda d: d.cls != "1899-12-30"),
             ("pasadena_firegis", "2999-01-01 install date (2015 copy)", lambda d: d.cls == "2999 / 9999 sentinel"),
             ("monrovia", "1899-12-30 in LastExercised/LastPainted", lambda d: d.f_1899),
             ("monrovia", "InstallYear 9999", lambda d: d.f_9999),
             ("monrovia", "InstallYear 1970 (bare year, likely real)", lambda d: d.install_class == "year_1970"),
             ("alhambra", "1899-12-30 in CHECKED", lambda d: d.f_1899),
             ("sgvwc_fuscoe", "YearInstal 9999", lambda d: d.f_9999),
             ("west_covina_mark43", "install date empty", lambda d: d.install_class == "null"),
             ("lacdpw_sma_hydrants", "install date empty", lambda d: d.install_class == "null")]
    for src, what, fn in specs:
        d = pts[pts.source == src]
        flag = fn(d).values
        if 5 <= flag.sum() <= len(d) - 5:
            r = joincount(d, flag); r.update({"source": src, "flag": what}); rows.append(r)
    jc = pd.DataFrame(rows)[["source", "flag", "n", "n_flagged", "BB_observed", "BB_mean_under_permutation", "BB_ratio", "p_sim_BB", "permutations", "k"]]
    jc.to_csv(os.path.join(OUT, "joincount.csv"), index=False)
    print(jc.to_string())
    json.dump(summary, open(os.path.join(OUT, "spatial_summary.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
