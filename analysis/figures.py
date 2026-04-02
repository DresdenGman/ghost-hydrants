"""Figure 1: exact-date spikes (log scale). Figure 2: county map of placeholder dates.
Palette: validated categorical slots 1-3 (blue #257de0, orange #f47230, aqua #00b894) on white;
everything that is not a placeholder is gray. Text stays in text inks."""
import collections, os, sys, gzip, json
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
sys.path.insert(0, os.path.dirname(__file__))
from load import ROOT, registry, to_frame, field_types, YEAR_FIELDS
from ghostdates import to_dt, classify, classify_year
from fingerprint import role_of
from spatial import esri_polys

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
GRAY, LIGHT = "#9a9a9a", "#d4d4d4"
FIG = os.path.join(ROOT, "figures")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": "#bdbdbd", "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})


def collect():
    """Return {panel: Counter(value -> n)} and per-panel field lists, over every non-excluded LA hydrant layer."""
    panels = {"install": collections.Counter(), "maint": collections.Counter(), "year": collections.Counter()}
    fields = {k: [] for k in panels}
    for e in registry():
        if e.get("role") != "hydrants" or e.get("exclude"):
            continue
        df, meta = to_frame(e["slug"])
        for name, typ in field_types(meta).items():
            if name not in df.columns:
                continue
            v = df[name].dropna()
            if typ == "Date":
                r = role_of(name)
                key = "install" if r == "install" else ("maint" if r == "maintenance" else None)
                if key is None or v.empty:
                    continue
                days = v.map(lambda x: to_dt(int(x)).date())
                panels[key].update(days); fields[key].append(f"{e['slug']}.{name} ({len(v)})")
            elif name.lower() in YEAR_FIELDS:
                ys = []
                for x in v:
                    s = "".join(ch for ch in str(x) if ch.isdigit())[:4]
                    if len(s) == 4:
                        ys.append(int(s))
                if ys:
                    panels["year"].update(ys); fields["year"].append(f"{e['slug']}.{name} ({len(ys)})")
    return panels, fields


def fig1():
    import datetime as dt
    panels, fields = collect()
    fig = plt.figure(figsize=(10, 8.2), dpi=200)
    gs = fig.add_gridspec(3, 2, width_ratios=[14, 1.3], hspace=0.55, wspace=0.05)
    titles = {"install": "a  Installation dates (date fields): records per exact calendar day",
              "maint": "b  Maintenance and inspection dates: records per exact calendar day",
              "year": "c  Installation years stored as numbers or text: records per year"}
    special = {dt.date(1899, 12, 30): (BLUE, "1899-12-30"), dt.date(1970, 1, 1): (ORANGE, "1970-01-01"),
               dt.date(2999, 1, 1): (AQUA, "2999-01-01"), 1899: (BLUE, "1899"), 9999: (AQUA, "9999")}
    for i, key in enumerate(["install", "maint", "year"]):
        c = panels[key]
        ax = fig.add_subplot(gs[i, 0]); axr = fig.add_subplot(gs[i, 1], sharey=ax)
        if key == "year":
            main = {k: v for k, v in c.items() if 1880 <= k <= 2030}; far = {k: v for k, v in c.items() if k > 2030}
            xs = list(main); conv = lambda k: k
        else:
            main = {k: v for k, v in c.items() if dt.date(1880, 1, 1) <= k <= dt.date(2030, 12, 31)}
            far = {k: v for k, v in c.items() if k > dt.date(2030, 12, 31)}
            conv = lambda k: k.year + (k.timetuple().tm_yday - 0.5) / 366
        for k, v in main.items():
            col = special.get(k, (GRAY, None))[0]
            ax.vlines(conv(k), 0.8, v, color=col, lw=1.6 if col != GRAY else 0.7, zorder=3 if col != GRAY else 2)
        for k, v in far.items():
            col = special.get(k, (GRAY, None))[0]
            axr.vlines(0, 0.8, v, color=col, lw=2.4)
            axr.text(0, v * 1.5, f"{special.get(k, (None, str(k)))[1]}\n{v:,}", ha="center", va="bottom", fontsize=8, color=INK)
        for k, (col, lab) in special.items():
            if k in main:
                ax.text(conv(k) + 1.2, main[k] * 1.25, f"{lab}  ({main[k]:,})", color=INK, fontsize=8, va="bottom",
                        fontweight="bold" if main[k] > 50 else "normal")
                ax.plot(conv(k), main[k], "o", ms=3.2, color=col, mec="white", mew=0.8, zorder=4)
        ax.set_yscale("log"); ax.set_ylim(0.8, 6000); ax.set_xlim(1885, 2030)
        ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True)
        ax.set_ylabel("records (log)")
        ax.set_title(titles[key], loc="left", fontsize=9.5, color=INK)
        axr.set_xlim(-1, 1); axr.set_xticks([]); axr.tick_params(labelleft=False)
        axr.spines["left"].set_visible(False)
        if not far:
            axr.text(0, 2, "none", ha="center", fontsize=7.5, color=INK2)
        axr.set_title("beyond 2030", fontsize=7.5, color=INK2)
        if key == "year" and 1970 in main:
            nb = (main.get(1969, 0) + main.get(1971, 0)) / 2
            ax.text(1970.8, main[1970] * 2.2, f"1970: {main[1970]} records, neighbours average {nb:.0f}.\nNo spike: a bare year 1970 looks real.",
                    fontsize=7.5, color=INK2, va="bottom")
        n = sum(c.values())
        ax.text(1.0, 1.02, f"{n:,} non-empty values", transform=ax.transAxes, ha="right", fontsize=7.5, color=INK2)
    fig.text(0.01, 0.005, "Sources: public ArcGIS layers of LA-area water and fire agencies, downloaded 2026-02-21 (see data/raw/MANIFEST.json). "
             "Each vertical line is one calendar day (a, b) or one year (c).\nSpikes are values shared by far more records than any real "
             "installation day would be. Blue = 1899-12-30 (OLE/Excel day zero), orange = 1970-01-01 (Unix zero), aqua = far-future sentinels.",
             fontsize=7, color=INK2)
    fig.suptitle("Placeholder dates stand out as single-day spikes in LA-area hydrant records", x=0.01, ha="left", fontsize=12, color=INK, y=0.95)
    fig.savefig(os.path.join(FIG, "fig1_exact_date_spikes.png"), bbox_inches="tight", facecolor="white")
    json.dump({k: v for k, v in fields.items()}, open(os.path.join(ROOT, "results", "fig1_fields.json"), "w"), indent=1)
    print("fig1 fields", fields)


def fig2():
    pts = pd.read_parquet(os.path.join(ROOT, "results", "points_classified.parquet"))
    bg = pts[pts.source.isin(["lacofd_countywide", "ladwp_lahub", "lacdpw_water_hydrant_public"])]
    dated = pts[~pts.source.isin(["lacofd_countywide", "ladwp_lahub", "lacdpw_water_hydrant_public", "glendale_verdugo", "smgov_hydrants_app"])]
    cities = esri_polys("bnd_cities")
    fig = plt.figure(figsize=(11, 7.6), dpi=200)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.75, 1], hspace=0.12, wspace=0.04)
    axm = fig.add_subplot(gs[:, 0]); axw = fig.add_subplot(gs[0, 1]); axe = fig.add_subplot(gs[1, 1])
    views = [(axm, (-118.95, -117.65, 33.70, 34.82), 0.15, 1.6),
             (axw, (-118.53, -118.44, 33.99, 34.06), 1.2, 9),
             (axe, (-118.20, -117.97, 34.05, 34.22), 0.9, 7)]
    order = [("no placeholder", GRAY), ("install date empty", GRAY), ("2999 / 9999 sentinel", AQUA), ("1970-01-01", ORANGE), ("1899-12-30", BLUE)]
    for ax, (x0, x1, y0, y1), sbg, sfl in views:
        cities.boundary.plot(ax=ax, color="#c8c8c8", lw=0.4 if ax is axm else 0.7, zorder=1)
        ax.scatter(bg.lon, bg.lat, s=sbg, color=LIGHT, lw=0, zorder=2, rasterized=True)
        for cls, col in order:
            d = dated[dated.cls == cls]
            flag = col != GRAY
            ax.scatter(d.lon, d.lat, s=sfl * (1.0 if flag else 0.45), color=col, lw=0.35 if flag else 0,
                       edgecolor="white" if flag else None, zorder=4 if flag else 3, rasterized=True)
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect(1 / np.cos(np.radians((y0 + y1) / 2)))
        ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(""); ax.set_ylabel("")
        for s in ax.spines.values():
            s.set_visible(ax is not axm); s.set_color("#bdbdbd")
        if ax is axm:
            for (a, b, c, d_) in [views[1][1], views[2][1]]:
                ax.add_patch(plt.Rectangle((a, c), b - a, d_ - c, fill=False, ec=INK2, lw=0.6, zorder=5))
    lab = dict(fontsize=7.5, color=INK, zorder=6)
    axm.text(-118.485, 33.965, "Santa Monica", ha="center", va="top", **lab)
    axm.text(-118.10, 34.235, "Pasadena · Monrovia · Alhambra", ha="center", **lab)
    axm.text(-117.91, 34.105, "West Covina", ha="center", **lab)
    axm.text(-118.78, 33.985, "Malibu (County Waterworks)", ha="center", va="top", **lab)
    axw.set_title("Santa Monica: 1,297 of 1,394 install dates = 1899-12-30", fontsize=8, color=INK, loc="left")
    axe.set_title("Pasadena (2015 copy: 2999-01-01), Monrovia, Alhambra (1899-12-30)", fontsize=8, color=INK, loc="left")
    handles = [Line2D([], [], ls="", marker="o", ms=6, mfc=BLUE, mec="white", label="1899-12-30 in a date field"),
               Line2D([], [], ls="", marker="o", ms=6, mfc=ORANGE, mec="white", label="1970-01-01 00:00 (Unix zero)"),
               Line2D([], [], ls="", marker="o", ms=6, mfc=AQUA, mec="white", label="2999-01-01 or year 9999 sentinel"),
               Line2D([], [], ls="", marker="o", ms=4, mfc=GRAY, mec=GRAY, label="date-bearing record, no placeholder"),
               Line2D([], [], ls="", marker="o", ms=3, mfc=LIGHT, mec=LIGHT, label="hydrant from layers with no date field"),
               Line2D([], [], color="#c8c8c8", lw=1, label="city boundary")]
    axm.legend(handles=handles, loc="lower left", frameon=False, fontsize=7.5, labelcolor=INK)
    n_bg, n_d = len(bg), len(dated)
    counts = dated.cls.value_counts()
    fig.suptitle("Where LA-area hydrant layers hold placeholder dates", x=0.01, ha="left", fontsize=12, color=INK)
    fig.text(0.01, 0.015, f"{n_d:,} records from layers with date fields; {n_bg:,} background hydrants from the LA County Fire, LADWP and "
             f"County Public Works layers (no dates). Placeholder counts: 1899-12-30 {counts.get('1899-12-30', 0):,}; "
             f"1970-01-01 {counts.get('1970-01-01', 0):,}; sentinels {counts.get('2999 / 9999 sentinel', 0):,}.\n"
             "City boundaries: LA County, as of 2022-08-31. Data downloaded 2026-02-21. Coordinates WGS84; aspect corrected for latitude.",
             fontsize=7, color=INK2)
    fig.savefig(os.path.join(FIG, "fig2_map_placeholders.png"), bbox_inches="tight", facecolor="white")
    print("fig2", n_d, n_bg, counts.to_dict())


if __name__ == "__main__":
    fig1(); fig2()
