"""Figures 4-12: more views of the same downloaded data (no new data, no field data).

Colour roles follow figures.py: blue = 1899-12-30, orange = 1970-01-01, aqua = 2999 / 9999 sentinels,
gray = no placeholder. Real (non-placeholder) years use one purple ramp, light = old, dark = recent.
"""
import json, os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from functools import lru_cache
sys.path.insert(0, os.path.dirname(__file__))
from load import ROOT, to_frame
from ghostdates import to_dt, classify
from spatial import esri_polys

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID, GRAY, LIGHT = "#191919", "#666666", "#e6e6e6", "#9a9a9a", "#d4d4d4"
YEARS = LinearSegmentedColormap.from_list("years", ["#e4dcf3", "#9b84cf", "#3f1d7a"])
FIG, RES = os.path.join(ROOT, "figures"), os.path.join(ROOT, "results")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#bdbdbd", "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 9.5, "axes.titlecolor": INK, "axes.titlelocation": "left"})
SOURCE = "Data: public ArcGIS layers downloaded 2026-02-21 (see data/raw/MANIFEST.json)."
NAMES = {"santa_monica": "Santa Monica (city)", "pasadena_whydrant": "Pasadena, 2024 copy (city)",
         "pasadena_firegis": "Pasadena, 2015 copy (city)", "monrovia": "Monrovia (city)", "alhambra": "Alhambra (city)",
         "west_covina_mark43": "West Covina (third-party copy)", "sgvwc_fuscoe": "San Gabriel Valley Water Co. (third-party copy)",
         "malibu_wesesa": "Malibu area (third-party copy)", "lacdpw_sma_hydrants": "LA County Public Works"}


@lru_cache(maxsize=1)
def per_record():
    return pd.read_parquet(os.path.join(RES, "per_record.parquet"))


@lru_cache(maxsize=1)
def points():
    return pd.read_parquet(os.path.join(RES, "points_classified.parquet"))


def save(fig, name, note=None):
    if note:
        fig.text(0.01, -0.01, note, fontsize=7, color=INK2, va="top", ha="left", transform=fig.transFigure)
    fig.savefig(os.path.join(FIG, name), bbox_inches="tight", facecolor="white", dpi=200)
    plt.close(fig)
    print("wrote", name)


def mapax(ax, box):
    x0, x1, y0, y1 = box
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect(1 / np.cos(np.radians((y0 + y1) / 2)))
    ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(""); ax.set_ylabel("")
    for s in ax.spines.values():
        s.set_visible(True); s.set_color("#bdbdbd")


# --- fig4: what each layer's install field holds -------------------------------------------------
GROUPS = [("1899-12-30", ["ole_1899_12_30"], BLUE), ("1970-01-01", ["unix_1970_01_01"], ORANGE),
          ("2999-01-01 or year 9999", ["far_future", "year_9999"], AQUA), ("empty", ["null"], "#5a5a5a"),
          ("Jan 1 or decade only", ["year_only_jan1", "decade_jan1", "decade_year"], "#b5b5b5"),
          ("exact date or year", ["precise", "other_year", "year_1970"], "#dcdcdc")]


def fig4():
    p = per_record()
    p = p[p.install_class != "no_field"]
    rows = []
    for src, d in p.groupby("source"):
        vc = d.install_class.value_counts()
        rows.append({"source": src, "n": len(d), **{g: int(sum(vc.get(c, 0) for c in cs)) for g, cs, _ in GROUPS}})
    t = pd.DataFrame(rows)
    t["ghost"] = t["1899-12-30"] + t["1970-01-01"] + t["2999-01-01 or year 9999"]
    t = t.sort_values("ghost", ascending=True)
    t.to_csv(os.path.join(RES, "install_field_composition.csv"), index=False)
    fig, ax = plt.subplots(figsize=(9, 4.2))
    y = np.arange(len(t))
    left = np.zeros(len(t))
    for g, _, col in GROUPS:
        share = t[g].to_numpy() / t.n.to_numpy()
        ax.barh(y, share, left=left, color=col, height=0.62, edgecolor="white", lw=1.2, label=g)
        left += share
    for i, r in enumerate(t.itertuples()):
        ax.text(1.01, i, f"{r.n:,}", va="center", fontsize=7.5, color=INK2)
    ax.set_yticks(y, [NAMES.get(s, s) for s in t.source], fontsize=8, color=INK)
    ax.set_xlim(0, 1); ax.set_xticks([0, .25, .5, .75, 1], ["0%", "25%", "50%", "75%", "100%"])
    ax.text(1.01, len(t) - 0.35, "records", fontsize=7.5, color=INK2)
    ax.legend(ncol=3, frameon=False, fontsize=7.5, loc="lower left", bbox_to_anchor=(0, 1.02), labelcolor=INK)
    ax.set_title("What the installation field holds, layer by layer", pad=34)
    ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
    save(fig, "fig4_install_field_by_layer.png",
         "Installation field = the best-filled install date field, or the install-year field where there is no date. "
         "Layers with no date field at all (County Fire 102,169; LADWP 60,372;\nCounty Public Works public view 24,676; Glendale 99,856) are not shown. " + SOURCE)


# --- fig5: West Covina file, blank install date by water purveyor --------------------------------
def fig5():
    pts = points()
    w = pts[pts.source == "west_covina_mark43"].copy()
    w["blank"] = w.install_class == "null"
    w["ws"] = w.WATER_SYSTEM_NAME.fillna("(outside every purveyor polygon)").str.title()
    t = w.groupby("ws").agg(n=("blank", "size"), blank=("blank", "sum")).reset_index()
    t["share"] = t.blank / t.n
    t = t.sort_values("share")
    t.to_csv(os.path.join(RES, "west_covina_empty_by_purveyor.csv"), index=False)
    water = esri_polys("bnd_water_systems")
    fig = plt.figure(figsize=(11, 4.6))
    gs = fig.add_gridspec(1, 2, width_ratios=[1, 1.15], wspace=0.35)
    ax = fig.add_subplot(gs[0]); axm = fig.add_subplot(gs[1])
    y = np.arange(len(t))
    ax.barh(y, t.share, color="#5a5a5a", height=0.6)
    ax.barh(y, 1 - t.share, left=t.share, color=LIGHT, height=0.6)
    for i, r in enumerate(t.itertuples()):
        ax.text(1.02, i, f"{r.blank:,} of {r.n:,}", va="center", fontsize=7.5, color=INK2)
    ax.set_yticks(y, t.ws, fontsize=7.5, color=INK); ax.tick_params(axis="y", length=0); ax.spines["left"].set_visible(False)
    ax.set_xlim(0, 1); ax.set_xticks([0, .5, 1], ["0%", "50%", "100%"])
    ax.set_title("a  Share of hydrants with no install date,\n    by water purveyor (same file, same city)")
    box = (w.lon.min() - 0.01, w.lon.max() + 0.01, w.lat.min() - 0.008, w.lat.max() + 0.008)
    water.boundary.plot(ax=axm, color="#c8c8c8", lw=0.6)
    d = w[~w.blank]; axm.scatter(d.lon, d.lat, s=2.5, color=LIGHT, lw=0, rasterized=True)
    d = w[w.blank]; axm.scatter(d.lon, d.lat, s=4, color="#3a3a3a", lw=0, rasterized=True)
    mapax(axm, box)
    axm.set_title("b  Dark = install date empty; light = date present.\n    Lines: water purveyor service areas")
    save(fig, "fig5_west_covina_purveyors.png",
         "One file of West Covina hydrants (published by a third-party account). Chi-square 2,431, df 7, Cramér's V 0.91. "
         "Purveyor polygons: California Drinking Water System Area Boundaries. " + SOURCE)


# --- fig6: Pasadena cleanup of 2999-01-01 ---------------------------------------------------------
def fig6():
    new, _ = to_frame("pasadena_whydrant")
    mod = pd.to_datetime(new.MODIFIEDDATE.dropna(), unit="ms").dt.to_period("M").value_counts().sort_index()
    bf = pd.read_csv(os.path.join(RES, "lineage_pasadena_backfill.csv"), dtype=str)
    bf_years = pd.to_datetime(bf.new_install, errors="coerce").dt.year.dropna()
    old = per_record().query("source == 'pasadena_firegis'")
    ok = old[old.install_class.isin(["precise", "year_only_jan1", "decade_jan1"])]
    other_years = ok.install_raw.astype(float).map(lambda v: to_dt(int(v)).year)
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 3.8), gridspec_kw={"wspace": 0.25})
    idx = mod.index.to_timestamp()
    a.bar(idx, mod.values, width=25, color=GRAY)
    top = mod.idxmax()
    a.bar(top.to_timestamp(), mod.max(), width=25, color=AQUA)
    a.set_yscale("log"); a.grid(axis="y", color=GRID, lw=0.6); a.set_axisbelow(True)
    a.annotate(f"May 2024: {mod.max():,} records edited\n(3,208 of them on 2024-05-09)", (top.to_timestamp(), mod.max()),
               xytext=(-150, -8), textcoords="offset points", fontsize=7.5, color=INK, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6))
    a.set_ylabel("records last edited in that month")
    a.set_title("a  Pasadena 2024 copy: when each record was last edited")
    bins = np.arange(1880, 2030, 5)
    b.hist([bf_years, other_years], bins=bins, stacked=True, color=[AQUA, LIGHT], edgecolor="white", lw=0.6,
           label=[f"were 2999-01-01 in 2015; year as filled in by 2024 ({len(bf_years):,})",
                  f"already had a real date in 2015 ({len(other_years):,})"])
    b.legend(frameon=False, fontsize=7.2, loc="upper left", labelcolor=INK)
    b.set_ylabel("hydrants per 5 years (stacked)"); b.set_xlabel("install year")
    b.grid(axis="y", color=GRID, lw=0.6); b.set_axisbelow(True)
    b.set_title("b  What the 2999-01-01 placeholders turned out to be")
    save(fig, "fig6_pasadena_cleanup.png",
         "Both copies matched on unique FACILITYID (3,214 matches). The 2015 copy (FireGIS) was last edited 2015-04-16; the 2024 copy (WHydrant) to 2024-09-17. " + SOURCE)


# --- fig7: bulk-load stamps -----------------------------------------------------------------------
def fig7():
    ld = pd.read_csv(os.path.join(RES, "load_dates.csv"))
    ld = ld[ld.source.isin(NAMES)]
    ld["date"] = pd.to_datetime(ld.date)
    srcs = [s for s in NAMES if s in set(ld.source)]
    fig, ax = plt.subplots(figsize=(10, 3.9))
    for i, s in enumerate(srcs):
        d = ld[ld.source == s]
        ax.axhline(i, color=GRID, lw=0.6, zorder=0)
        ax.scatter(d.date, [i] * len(d), s=np.clip(d.n, 1, None) ** 0.75 * 0.9, color="#5a5a5a", alpha=0.55, lw=0, zorder=2)
        big = d.loc[d.n.idxmax()]
        ax.text(big.date, i + 0.32, f"{big.date:%Y-%m-%d}: {int(big.n):,}", fontsize=7, color=INK, ha="center")
    ax.set_yticks(range(len(srcs)), [NAMES[s] for s in srcs], fontsize=8, color=INK)
    ax.tick_params(axis="y", length=0); ax.spines["left"].set_visible(False)
    ax.set_ylim(-0.6, len(srcs) - 0.2)
    ax.set_title("When records were written: system create / edit stamps (dot area = records stamped that day)")
    save(fig, "fig7_bulk_load_stamps.png",
         "Only the top dates of each layer's system date fields are shown (results/load_dates.csv). "
         "A single large dot means the whole layer was loaded or rewritten in one batch. " + SOURCE)


# --- fig8: join counts ----------------------------------------------------------------------------
def fig8():
    j = pd.read_csv(os.path.join(RES, "joincount.csv")).iloc[::-1].reset_index(drop=True)
    col = {"1899": BLUE, "2999": AQUA, "9999": AQUA}
    fig, ax = plt.subplots(figsize=(9, 3.9))
    for i, r in j.iterrows():
        c = next((v for k, v in col.items() if k in r.flag and "1970" not in r.flag and "real" not in r.flag), GRAY)
        ax.plot([1, r.BB_ratio], [i, i], color=GRID, lw=2, zorder=1)
        ax.scatter(r.BB_ratio, i, s=60, color=c, edgecolor="white", lw=1.2, zorder=3)
        ax.text(r.BB_ratio * 1.08, i, f"{r.BB_ratio:.2f}  (p = {r.p_sim_BB:.4f})", va="center", fontsize=7.5, color=INK2)
    ax.set_xscale("log"); ax.axvline(1, color=INK2, lw=0.8)
    ax.set_xlim(0.8, 60)
    ax.set_yticks(range(len(j)), [f"{NAMES.get(r.source, r.source)}: {r.flag.replace(' (2015 copy)', '')}" for r in j.itertuples()], fontsize=7.5, color=INK)
    ax.tick_params(axis="y", length=0); ax.spines["left"].set_visible(False)
    ax.set_xticks([1, 2, 5, 10, 20, 50], ["1 (random)", "2", "5", "10", "20", "50"])
    ax.set_xlabel("flagged–flagged neighbour pairs, observed ÷ mean of 9,999 random permutations")
    ax.set_title("Every placeholder class sits in clumps, not scattered at random")
    save(fig, "fig8_join_counts.png", "Join-count test (esda), k = 8 nearest neighbours in EPSG:3310, seed 12345. "
         "Gray rows are not placeholders: Santa Monica's few real dates, the Monrovia bare year 1970 (a real year) and blank dates. " + SOURCE)


# --- fig9: Monrovia maintenance dates by pressure zone --------------------------------------------
def fig9():
    m, _ = to_frame("monrovia")
    m["cls"] = m.LastExercised.map(classify)
    m["state"] = np.where(m.cls == "ole_1899_12_30", "1899", np.where(m.LastExercised.isna(), "empty", "date"))
    zones = ["Ridg_Oak", "Clov_May_Ivy", "Noru_Upper_Clover", "Emerson", "Mountain"]
    t = m[m.Pres_Zone.isin(zones)].groupby("Pres_Zone").state.value_counts().unstack(fill_value=0).reindex(zones)
    t.to_csv(os.path.join(RES, "monrovia_lastexercised_by_zone.csv"))
    fig = plt.figure(figsize=(11, 4.6))
    gs = fig.add_gridspec(1, 2, width_ratios=[1, 1.1], wspace=0.3)
    a = fig.add_subplot(gs[0]); b = fig.add_subplot(gs[1])
    sh = t.div(t.sum(axis=1), axis=0)
    y = np.arange(len(t))
    a.barh(y, sh.get("1899", 0), color=BLUE, height=0.6, label="1899-12-30")
    a.barh(y, sh.get("empty", 0), left=sh.get("1899", 0), color=LIGHT, height=0.6, label="empty")
    for i, z in enumerate(zones):
        a.text(1.02, i, f"{t.loc[z].get('1899', 0)} of {t.loc[z].sum()}", va="center", fontsize=7.5, color=INK2)
    a.set_yticks(y, zones, color=INK); a.tick_params(axis="y", length=0); a.spines["left"].set_visible(False)
    a.set_xlim(0, 1); a.set_xticks([0, .5, 1], ["0%", "50%", "100%"])
    a.legend(frameon=False, fontsize=7.5, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, labelcolor=INK)
    a.set_title("a  'Last exercised' date by pressure zone", pad=22)
    for st, col, s in [("empty", LIGHT, 5), ("date", GRAY, 5), ("1899", BLUE, 7)]:
        d = m[m.state == st]
        b.scatter(d._lon, d._lat, s=s, color=col, lw=0, rasterized=True)
    mapax(b, (m._lon.min() - .004, m._lon.max() + .004, m._lat.min() - .004, m._lat.max() + .004))
    b.set_title("b  Monrovia hydrants: blue = 1899-12-30, light = empty")
    save(fig, "fig9_monrovia_zones.png", "LastExercised and LastPainted hold 1899-12-30 for the same 677 hydrants. "
         "Chi-square over the five main zones 429, df 5, Cramér's V 0.60. " + SOURCE)


# --- fig10: field sample map ----------------------------------------------------------------------
def fig10():
    s15 = pd.read_csv(os.path.join(ROOT, "data", "field", "sample_15.csv"))
    res = pd.read_csv(os.path.join(ROOT, "data", "field", "sample_reserve.csv"))
    p = per_record()
    ghost = {"ole_1899_12_30", "unix_1970_01_01", "jan1_1900", "far_future", "year_1899", "year_1900", "year_9999"}
    pool = p[p.official & p.install_class.isin(ghost) & p.lat.notna()]
    cities = esri_polys("bnd_cities")
    boxes = [("Santa Monica", (-118.52, -118.44, 33.995, 34.05)), ("Pasadena", (-118.20, -118.06, 34.11, 34.23)),
             ("Monrovia", (-118.03, -117.97, 34.13, 34.18))]
    fig, axs = plt.subplots(1, 3, figsize=(12, 4.4), gridspec_kw={"wspace": 0.05})
    for ax, (name, box) in zip(axs, boxes):
        cities.boundary.plot(ax=ax, color="#c8c8c8", lw=0.6)
        ax.scatter(pool.lon, pool.lat, s=2.5, color=LIGHT, lw=0, rasterized=True)
        ax.scatter(res.lon, res.lat, s=26, facecolor="white", edgecolor=INK2, lw=1)
        ax.scatter(s15.lon, s15.lat, s=46, color=INK, edgecolor="white", lw=1)
        x0, x1, y0, y1 = box
        for r in s15.itertuples():
            if x0 < r.lon < x1 and y0 < r.lat < y1:
                ax.annotate(str(r.sample_rank), (r.lon, r.lat), xytext=(4, 3), textcoords="offset points", fontsize=8, color=INK)
        mapax(ax, box); ax.set_title(name)
    handles = [Line2D([], [], ls="", marker="o", ms=7, mfc=INK, mec="white", label="sample of 15 (number = visit order)"),
               Line2D([], [], ls="", marker="o", ms=6, mfc="white", mec=INK2, label="10 reserves"),
               Line2D([], [], ls="", marker="o", ms=3, mfc=LIGHT, mec=LIGHT, label="sampling pool (2,211 placeholder hydrants)")]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=8, bbox_to_anchor=(0.5, -0.02), labelcolor=INK)
    fig.suptitle("Where to check the casting year: random field sample (seed 20261215)", x=0.01, ha="left", fontsize=11, color=INK)
    save(fig, "fig10_field_sample.png", "\nNot visited yet. data/field/ground_truth.csv is empty until someone reads the castings. " + SOURCE)


# --- fig11: Santa Monica serial-field years -------------------------------------------------------
def fig11():
    r, _ = to_frame("santa_monica")
    r["cls"] = r.instdate.map(classify)
    r["sy"] = r.serial__.fillna("").str.extract(r"YR\.?\s*(\d{4})")[0].astype(float)
    r = r[r.sy.between(1850, 2026)]
    both = r[(r.cls != "ole_1899_12_30") & r.instdate.notna()].copy()
    both["iy"] = both.instdate.map(lambda v: to_dt(int(v)).year)
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4), gridspec_kw={"wspace": 0.3, "width_ratios": [1, 1.25]})
    a.plot([1950, 2025], [1950, 2025], color=INK2, lw=0.7, ls="--")
    a.scatter(both.sy, both.iy, s=26, color="#5a5a5a", edgecolor="white", lw=0.8)
    a.text(1952, 2017, "install = serial year", fontsize=7.5, color=INK2, rotation=0)
    a.set_xlabel("'YR' year in the serial field"); a.set_ylabel("year in the install-date field")
    a.set_xlim(1950, 2025); a.set_ylim(1950, 2025); a.set_aspect("equal")
    a.set_title(f"a  The {len(both)} hydrants that have both")
    g = r[r.cls == "ole_1899_12_30"].copy()
    g["maker"] = g.manufacturer.fillna("(blank)").replace("", "(blank)")
    makers = g.maker.value_counts().index[:5]
    rng = np.random.default_rng(1)
    for i, mk in enumerate(makers):
        d = g[g.maker == mk].sy
        b.scatter(d, i + rng.uniform(-0.22, 0.22, len(d)), s=7, color=BLUE, alpha=0.55, lw=0)
        b.text(2027, i, f"n = {len(d)}, median {d.median():.0f}", va="center", fontsize=7.5, color=INK2)
    b.set_yticks(range(len(makers)), makers, color=INK); b.tick_params(axis="y", length=0); b.spines["left"].set_visible(False)
    b.set_xlim(1950, 2045); b.set_xticks([1960, 1980, 2000, 2020])
    b.set_xlabel("'YR' year in the serial field")
    b.set_title("b  Hydrants whose install date reads 1899-12-30, by maker")
    save(fig, "fig11_santa_monica_serial_years.png",
         "In panel a, 44 of 46 points sit on or above the line: the serial-field year is usually not later than the install year. "
         "The layer does not document the field. " + SOURCE)


# --- fig12: placeholder class by water system -----------------------------------------------------
def fig12():
    t = pd.read_csv(os.path.join(RES, "contingency_water_system.csv")).set_index("WATER_SYSTEM_NAME")
    t = t[t.sum(axis=1) >= 30]
    sh = t.div(t.sum(axis=1), axis=0)
    order = ["1899-12-30", "1970-01-01", "2999 / 9999 sentinel", "install date empty", "no placeholder"]
    sh = sh[order].sort_values(["1899-12-30", "2999 / 9999 sentinel", "install date empty"], ascending=False)
    cmap = LinearSegmentedColormap.from_list("share", ["#ffffff", "#5a5a5a"])
    fig, ax = plt.subplots(figsize=(8.5, 0.32 * len(sh) + 1.6))
    ax.imshow(sh.values, cmap=cmap, vmin=0, vmax=1, aspect="auto")
    for i in range(sh.shape[0]):
        for j in range(sh.shape[1]):
            v = sh.values[i, j]
            if v >= 0.005:
                ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=7, color="white" if v > 0.55 else INK)
    ax.set_xticks(range(len(order)), order, fontsize=7.5, color=INK, rotation=0)
    ax.xaxis.tick_top()
    labels = [f"{n.title()[:46]}  ({int(t.loc[n].sum()):,})" for n in sh.index]
    ax.set_yticks(range(len(sh)), labels, fontsize=7.5, color=INK)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title("Install-field class by water system (row shares; systems with 30+ hydrants)", pad=26)
    save(fig, "fig12_water_system_shares.png", "Hydrants from the seven date-bearing layers in the main analysis, joined to the state's "
         "water-system service areas. " + SOURCE)


# --- fig13: day of year of install dates (heaping on 1 January) -----------------------------------
def fig13():
    p = per_record()
    date_classes = {"precise", "year_only_jan1", "decade_jan1"}
    d = p[p.install_class.isin(date_classes)].copy()
    d["doy"] = d.install_raw.astype(float).map(lambda v: to_dt(int(v)).timetuple().tm_yday)
    srcs = [s for s in NAMES if s in set(d.source)]
    fig, axs = plt.subplots(2, 3, figsize=(11, 5.6), sharex=True, gridspec_kw={"hspace": 0.55, "wspace": 0.3})
    rows = []
    for ax, src in zip(axs.flat, srcs):
        x = d[d.source == src].doy
        c = x.value_counts().reindex(range(1, 367), fill_value=0)
        ax.bar(c.index, c.values, width=1.0, color=GRAY)
        ax.bar([1], [c[1]], width=3, color=INK)
        share = c[1] / c.sum()
        rows.append({"source": src, "dated": int(c.sum()), "jan1": int(c[1]), "share_jan1": round(float(share), 4),
                     "expected_if_uniform": round(1 / 365.25, 4)})
        ax.set_title(f"{NAMES[src]}\nJan 1: {c[1]:,} of {c.sum():,} ({share:.0%})", fontsize=8)
        ax.set_yscale("symlog", linthresh=5); ax.set_xticks([1, 91, 182, 274], ["Jan", "Apr", "Jul", "Oct"])
        ax.grid(axis="y", color=GRID, lw=0.5); ax.set_axisbelow(True)
    for ax in list(axs.flat)[len(srcs):]:
        ax.axis("off")
    pd.DataFrame(rows).to_csv(os.path.join(RES, "install_day_of_year_jan1.csv"), index=False)
    fig.suptitle("Day of year of real install dates: how many fall on 1 January (dark bar; about 0.3% expected by chance)",
                 x=0.01, ha="left", fontsize=10.5, color=INK)
    save(fig, "fig13_jan1_heaping.png", "Only dates that are not placeholders. A 1 January date probably means only the year was known. "
         "Vertical axis is symmetric-log. " + SOURCE)


if __name__ == "__main__":
    for f in (fig4, fig5, fig6, fig7, fig8, fig9, fig10, fig11, fig12, fig13):
        f()
