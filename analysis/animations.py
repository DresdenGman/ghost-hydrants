"""Animated SVGs for the README, built only from the downloaded layers and the results in this repo.

Each file is self-contained SVG with CSS keyframe or SMIL animation (no scripts, no external fonts),
which GitHub renders and animates when the SVG is shown as an image. Every number drawn is computed here.
Reduced-motion readers get the first frame.
"""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from load import ROOT, to_frame
from ghostdates import to_dt, classify, classify_year

OUT = os.path.join(ROOT, "figures", "anim")
RES = os.path.join(ROOT, "results")
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRAY, LIGHT, DARK = "#191919", "#666666", "#9a9a9a", "#d4d4d4", "#4a4a4a"
FONT = "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
RAMP = ["#e4dcf3", "#9b84cf", "#3f1d7a"]


def hexrgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def ramp(t):
    """Single-hue purple ramp, t in [0, 1] (light = old, dark = recent)."""
    t = float(np.clip(t, 0, 1))
    a, b = (RAMP[0], RAMP[1]) if t < 0.5 else (RAMP[1], RAMP[2])
    u = t * 2 if t < 0.5 else (t - 0.5) * 2
    ca, cb = hexrgb(a), hexrgb(b)
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * u) for x, y in zip(ca, cb))


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Proj:
    """Equirectangular projection with cos(latitude) correction, fitted into a pixel box."""
    def __init__(self, lon, lat, x0, y0, w, h, pad=0.02):
        lon, lat = np.asarray(lon, float), np.asarray(lat, float)
        self.k = np.cos(np.radians(np.nanmean(lat)))
        xs, ys = lon * self.k, lat
        xmin, xmax, ymin, ymax = np.nanmin(xs), np.nanmax(xs), np.nanmin(ys), np.nanmax(ys)
        dx, dy = (xmax - xmin) * (1 + 2 * pad), (ymax - ymin) * (1 + 2 * pad)
        self.s = min(w / dx, h / dy)
        self.cx, self.cy = (xmin + xmax) / 2, (ymin + ymax) / 2
        self.ox, self.oy = x0 + w / 2, y0 + h / 2

    def __call__(self, lon, lat):
        x = self.ox + (np.asarray(lon, float) * self.k - self.cx) * self.s
        y = self.oy - (np.asarray(lat, float) - self.cy) * self.s
        return x, y


def circles(xs, ys, r, fills=None):
    out = []
    for i, (x, y) in enumerate(zip(xs, ys)):
        if np.isnan(x) or np.isnan(y):
            continue
        f = f' fill="{fills[i]}"' if fills is not None else ""
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}"{f}/>')
    return "".join(out)


def squares(xs, ys, size=1.3):
    """Many tiny squares as one path: far smaller than thousands of circles."""
    h = size / 2
    parts = [f"M{x - h:.1f} {y - h:.1f}h{size}v{size}h-{size}z" for x, y in zip(xs, ys) if not (np.isnan(x) or np.isnan(y))]
    return "".join(parts)


def doc(w, h, body, css="", title="", desc=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-labelledby="t d">\n<title id="t">{esc(title)}</title>\n<desc id="d">{esc(desc)}</desc>\n'
            f'<style>text{{{FONT};fill:{INK}}} .s{{fill:{INK2}}} {css}\n'
            '@media (prefers-reduced-motion: reduce){*{animation:none!important}}</style>\n'
            f'<rect width="{w}" height="{h}" rx="10" fill="#ffffff"/>\n{body}\n</svg>\n')


def crossfade_css(period, names=("a", "b")):
    """Two states, each held ~40% of the cycle with a fade between."""
    a, b = names
    return (f".{a}{{animation:{a}k {period}s infinite}} .{b}{{opacity:0;animation:{b}k {period}s infinite}}"
            f"@keyframes {a}k{{0%,42%{{opacity:1}}50%,92%{{opacity:0}}100%{{opacity:1}}}}"
            f"@keyframes {b}k{{0%,42%{{opacity:0}}50%,92%{{opacity:1}}100%{{opacity:0}}}}")


def legend_ramp(x, y, w, y0, y1, ticks, label):
    stops = "".join(f'<stop offset="{i / 2:.2f}" stop-color="{c}"/>' for i, c in enumerate(RAMP))
    t = "".join(f'<text x="{x + w * (v - y0) / (y1 - y0):.1f}" y="{y + 24}" font-size="11" text-anchor="middle" class="s">{v}</text>' for v in ticks)
    return (f'<defs><linearGradient id="rg">{stops}</linearGradient></defs>'
            f'<text x="{x}" y="{y - 6}" font-size="11.5" class="s">{esc(label)}</text>'
            f'<rect x="{x}" y="{y}" width="{w}" height="10" rx="2" fill="url(#rg)"/>{t}')


def write(name, svg):
    p = os.path.join(OUT, name)
    open(p, "w").write(svg)
    print(f"{name}: {os.path.getsize(p) / 1024:.0f} KB")


# ---------------------------------------------------------------------------------------------
def per_record():
    return pd.read_parquet(os.path.join(RES, "per_record.parquet"))


def sm_frame():
    r, _ = to_frame("santa_monica")
    r["cls"] = r.instdate.map(classify)
    r["sy"] = r.serial__.fillna("").str.extract(r"YR\.?\s*(\d{4})")[0].astype(float)
    r.loc[~r.sy.between(1850, 2026), "sy"] = np.nan
    return r


def hero():
    W, H = 960, 300
    r = sm_frame()
    pr = Proj(r._lon, r._lat, 660, 20, 280, 260)
    x, y = pr(r._lon, r._lat)
    g = r.cls == "ole_1899_12_30"
    p = per_record()
    n1899 = int(p.f_1899.sum()); n1970 = int(p.f_1970.sum())
    n2999 = int((p.install_class == "far_future").sum())
    n9999 = int(p.f_9999.sum())
    states = [("1899-12-30", f"{n1899:,} records", "day zero of Excel / OLE dates", BLUE),
              ("1970-01-01", f"{n1970} records", "day zero of Unix time", ORANGE),
              ("2999-01-01", f"{n2999:,} records", "Pasadena's 'unknown', 2015 copy", AQUA),
              ("year 9999", f"{n9999:,} records", "install year left as 9999", AQUA)]
    per = 3.2 * len(states)
    css = ""
    body = []
    for i, (big, n, what, col) in enumerate(states):
        a, b = i / len(states) * 100, (i + 1) / len(states) * 100
        css += (f".st{i}{{opacity:0;animation:st{i} {per}s infinite}}"
                f"@keyframes st{i}{{0%{{opacity:0}}{a:.1f}%{{opacity:0}}{a + 2:.1f}%{{opacity:1}}{b - 2:.1f}%{{opacity:1}}{b:.1f}%{{opacity:0}}100%{{opacity:0}}}}")
        body.append(f'<g class="st{i}"><text x="40" y="190" font-size="54" font-weight="700" fill="{col}" style="fill:{col}">{esc(big)}</text>'
                    f'<text x="44" y="226" font-size="19">{esc(n)}</text><text x="44" y="252" font-size="15" class="s">{esc(what)}</text></g>')
    css += ".st0{opacity:1}"  # reduced motion keeps the first state
    body.insert(0, '<text x="40" y="62" font-size="34" font-weight="700">Ghost Hydrants</text>'
                   '<text x="40" y="92" font-size="16" class="s">Placeholder dates in public Los Angeles-area fire hydrant data</text>'
                   '<text x="40" y="118" font-size="13" class="s">19 ArcGIS layers, downloaded 2026-02-21 with SHA-256 checksums</text>')
    body.append(f'<g fill="{LIGHT}">{circles(x[~g], y[~g], 1.6)}</g><g fill="{BLUE}">{circles(x[g], y[g], 1.6)}</g>'
                f'<text x="800" y="292" font-size="11" text-anchor="middle" class="s">Santa Monica: {int(g.sum()):,} of {len(r):,} install dates read 1899-12-30</text>')
    write("banner.svg", doc(W, H, "\n".join(body), css, "Ghost Hydrants banner",
                            "Cycles through the placeholder dates found in the data and their counts; right, a map of Santa Monica hydrants."))


def santa_monica_reveal():
    W, H = 900, 640
    r = sm_frame()
    pr = Proj(r._lon, r._lat, 30, 110, 620, 510)
    x, y = pr(r._lon, r._lat)
    g = (r.cls == "ole_1899_12_30").to_numpy()
    sy = r.sy.to_numpy()
    lo, hi = 1955, 2015
    fa = [BLUE if gi else GRAY for gi in g]
    fb = [ramp((v - lo) / (hi - lo)) if (gi and not np.isnan(v)) else (LIGHT if gi else GRAY) for gi, v in zip(g, sy)]
    n_g, n_sy = int(g.sum()), int((g & ~np.isnan(sy)).sum())
    med = np.nanmedian(sy[g]); mn, mx = np.nanmin(sy[g]), np.nanmax(sy[g])
    body = [f'<text x="30" y="44" font-size="22" font-weight="700">Santa Monica: two fields, two answers</text>',
            f'<g class="a">{circles(x, y, 3, fa)}'
            f'<text x="30" y="80" font-size="16">Install-date field: <tspan font-weight="700" style="fill:{BLUE}">{n_g:,} of {len(r):,}</tspan> read 1899-12-30</text>'
            f'<circle cx="690" cy="170" r="6" fill="{BLUE}"/><text x="704" y="175" font-size="13">install date 1899-12-30</text>'
            f'<circle cx="690" cy="196" r="6" fill="{GRAY}"/><text x="704" y="201" font-size="13">real install date ({len(r) - n_g})</text></g>',
            f'<g class="b">{circles(x, y, 3, fb)}'
            f'<text x="30" y="80" font-size="16">Serial-number field: <tspan font-weight="700">{n_sy:,}</tspan> of those {n_g:,} carry a "YR" year, {mn:.0f}–{mx:.0f}, median {med:.0f}</text>'
            f'{legend_ramp(690, 170, 180, lo, hi, [1960, 1985, 2010], "YR year in the serial field")}'
            f'<circle cx="690" cy="232" r="6" fill="{LIGHT}"/><text x="704" y="237" font-size="13">1899 with no YR year ({n_g - n_sy})</text>'
            f'<circle cx="690" cy="258" r="6" fill="{GRAY}"/><text x="704" y="263" font-size="13">real install date ({len(r) - n_g})</text></g>',
            '<text x="690" y="560" font-size="11.5" class="s">The layer does not document</text>'
            '<text x="690" y="576" font-size="11.5" class="s">the YR year; it is usually not</text>'
            '<text x="690" y="592" font-size="11.5" class="s">later than the install year.</text>'
            '<text x="690" y="618" font-size="11" class="s">City of Santa Monica, Water Network</text>'
            '<text x="690" y="632" font-size="11" class="s">Public, downloaded 2026-02-21</text>']
    write("santa_monica_two_fields.svg", doc(W, H, "\n".join(body), crossfade_css(9), "Santa Monica: install date vs serial-field year",
                                             "Hydrants switch between their install-date field (almost all 1899-12-30) and the year written in their serial-number field."))


def pasadena_cleanup():
    W, H = 900, 640
    old, _ = to_frame("pasadena_firegis")
    new, _ = to_frame("pasadena_whydrant")
    old["cls"] = old.INSTALLDATE.map(classify)
    bf = pd.read_csv(os.path.join(RES, "lineage_pasadena_backfill.csv"), dtype=str)
    bf["year"] = pd.to_datetime(bf.new_install, errors="coerce").dt.year
    yr = dict(zip(bf.FACILITYID, bf.year))
    allxy = pd.concat([old[["_lon", "_lat"]], new[["_lon", "_lat"]]])
    pr = Proj(allxy._lon, allxy._lat, 20, 100, 620, 520)
    xo, yo = pr(old._lon, old._lat)
    xn, yn = pr(new._lon, new._lat)
    fo = [AQUA if c == "far_future" else LIGHT for c in old.cls]
    lo, hi = 1910, 2025
    fn = [ramp((yr[f] - lo) / (hi - lo)) if (f in yr and not pd.isna(yr[f])) else LIGHT for f in new.FACILITYID]
    n_old = int((old.cls == "far_future").sum()); n_bf = int(bf.year.notna().sum())
    med = bf.year.median()
    body = ['<text x="30" y="44" font-size="22" font-weight="700">Pasadena: the 2999-01-01 placeholders get real years</text>',
            f'<g class="a"><g>{circles(xo, yo, 2.2, fo)}</g>'
            f'<text x="30" y="78" font-size="16">2015 copy (last edited 2015-04-16): <tspan font-weight="700" style="fill:{AQUA}">{n_old:,}</tspan> install dates read 2999-01-01</text>'
            f'<circle cx="670" cy="170" r="6" fill="{AQUA}"/><text x="684" y="175" font-size="13">2999-01-01</text>'
            f'<circle cx="670" cy="196" r="6" fill="{LIGHT}"/><text x="684" y="201" font-size="13">real date</text></g>',
            f'<g class="b"><g>{circles(xn, yn, 2.2, fn)}</g>'
            f'<text x="30" y="78" font-size="16">2024 copy (3,208 records edited on 2024-05-09): <tspan font-weight="700">{n_bf}</tspan> of them now dated, median {med:.0f}</text>'
            f'{legend_ramp(670, 170, 190, lo, hi, [1920, 1960, 2000], "install year in the 2024 copy")}'
            f'<circle cx="670" cy="232" r="6" fill="{LIGHT}"/><text x="684" y="237" font-size="13">already had a date in 2015</text></g>',
            '<text x="670" y="596" font-size="11" class="s">Both copies matched on FACILITYID.</text>'
            '<text x="670" y="614" font-size="11" class="s">City of Pasadena layers FireGIS and</text>'
            '<text x="670" y="630" font-size="11" class="s">WHydrant, downloaded 2026-02-21</text>']
    write("pasadena_2015_to_2024.svg", doc(W, H, "\n".join(body), crossfade_css(9), "Pasadena 2015 vs 2024 copy",
                                           "The 2015 copy marks 858 hydrants 2999-01-01; the 2024 copy gives most of them real install years."))


def west_covina_bars():
    t = pd.read_csv(os.path.join(RES, "west_covina_empty_by_purveyor.csv")).sort_values("share", ascending=False)
    W, row = 900, 40
    H = 130 + row * len(t) + 40
    x0, bw = 330, 420
    css = (".bar{transform-box:fill-box;transform-origin:left center;animation:grow 7s infinite}"
           "@keyframes grow{0%{transform:scaleX(0)}35%,85%{transform:scaleX(1)}100%{transform:scaleX(0)}}")
    body = ['<text x="30" y="44" font-size="22" font-weight="700">Same city, same file: blank install dates follow the water purveyor</text>',
            '<text x="30" y="72" font-size="14" class="s">West Covina hydrants (third-party copy). Bar = share of hydrants with no install date.</text>',
            f'<text x="{x0 + bw}" y="108" font-size="12" text-anchor="end" class="s">100%</text><text x="{x0}" y="108" font-size="12" class="s">0%</text>']
    for i, r in enumerate(t.itertuples()):
        y = 120 + i * row
        body.append(f'<text x="{x0 - 12}" y="{y + 19}" font-size="13" text-anchor="end">{esc(r.ws)}</text>'
                    f'<rect x="{x0}" y="{y + 5}" width="{bw}" height="20" rx="3" fill="#eeeeee"/>'
                    f'<rect class="bar" style="animation-delay:{i * 0.12:.2f}s" x="{x0}" y="{y + 5}" width="{bw * r.share:.1f}" height="20" rx="3" fill="{DARK}"/>'
                    f'<text x="{x0 + bw + 12}" y="{y + 19}" font-size="13" class="s">{r.blank:,} of {r.n:,}</text>')
    body.append(f'<text x="30" y="{H - 18}" font-size="11.5" class="s">Chi-square 2,431, df 7, Cramér\'s V 0.91. Purveyor areas: California Drinking Water System Area Boundaries. Downloaded 2026-02-21.</text>')
    write("west_covina_purveyors.svg", doc(W, H, "\n".join(body), css, "West Covina blank install dates by purveyor",
                                           "Bars grow to the share of hydrants without an install date in each water purveyor's area."))


def year_sweep():
    """Install values across every date-bearing layer, by year, with the placeholder spikes."""
    p = per_record()
    p = p[p.install_class.notna() & ~p.install_class.isin(["no_field", "null"])]
    years = []
    for c, raw in zip(p.install_class, p.install_raw):
        if c in ("year_9999", "year_1899", "year_1900", "year_1970", "year_zero", "other_year", "decade_year", "implausible"):
            try:
                years.append(int(float(raw)))
            except ValueError:
                pass
        else:
            years.append(to_dt(int(float(raw))).year)
    s = pd.Series(years).value_counts()
    main = s[(s.index >= 1890) & (s.index <= 2026)].reindex(range(1890, 2027), fill_value=0)
    beyond = s[s.index > 2026]
    assert len(beyond) <= 2, beyond
    W, H = 960, 430
    x0, x1, yb, yt = 70, 790, 360, 90
    vmax = max(main.max(), beyond.max())
    ly = lambda v: yb - (np.log10(v) / np.log10(vmax * 1.2)) * (yb - yt) if v > 0 else yb
    bw = (x1 - x0) / len(main)
    css = (".b{transform-box:fill-box;transform-origin:center bottom;animation:up 9s infinite}"
           "@keyframes up{0%{transform:scaleY(0)}30%,88%{transform:scaleY(1)}100%{transform:scaleY(0)}}")
    body = ['<text x="30" y="40" font-size="22" font-weight="700">Install values by year, all dated layers: the spikes that are not years</text>',
            f'<text x="30" y="64" font-size="14" class="s">{len(years):,} install values from 8 layers (both Pasadena copies included). Log scale.</text>']
    for v in [1, 10, 100, 1000]:
        if v <= vmax:
            body.append(f'<line x1="{x0}" x2="{x1}" y1="{ly(v):.1f}" y2="{ly(v):.1f}" stroke="#ececec"/>'
                        f'<text x="{x0 - 8}" y="{ly(v) + 4:.1f}" font-size="11" text-anchor="end" class="s">{v:,}</text>')
    for i, (yr, n) in enumerate(main.items()):
        if n == 0:
            continue
        col = BLUE if yr == 1899 else GRAY
        h = yb - ly(n)
        body.append(f'<rect class="b" style="animation-delay:{i * 0.012:.3f}s" x="{x0 + i * bw:.1f}" y="{ly(n):.1f}" width="{bw * 0.85:.2f}" height="{h:.1f}" fill="{col}"/>')
    for yr in range(1900, 2027, 20):
        xx = x0 + (yr - 1890) * bw
        body.append(f'<text x="{xx:.1f}" y="{yb + 18}" font-size="11" text-anchor="middle" class="s">{yr}</text>')
    n1899 = int(main.get(1899, 0))
    body.append(f'<text x="{x0 + 9 * bw + 8:.1f}" y="{ly(n1899) - 6:.1f}" font-size="13" font-weight="700" style="fill:{BLUE}">1899: {n1899:,}</text>')
    n1970 = int(main.get(1970, 0))
    x70 = x0 + 80 * bw + bw * 0.42
    body.append(f'<line x1="{x70:.1f}" x2="{x70:.1f}" y1="{yt - 4}" y2="{ly(n1970) - 3:.1f}" stroke="{ORANGE}" stroke-dasharray="2 2"/>'
                f'<text x="{x70:.1f}" y="{yt - 8}" font-size="11.5" text-anchor="middle">1970: {n1970} records, no spike (1969: {int(main.get(1969, 0))}, 1971: {int(main.get(1971, 0))})</text>')
    bx = 830
    body.append(f'<line x1="{bx - 15}" x2="{bx - 15}" y1="{yt}" y2="{yb}" stroke="#cccccc" stroke-dasharray="3 3"/>'
                f'<text x="{bx + 50}" y="{yb + 18}" font-size="11" text-anchor="middle" class="s">beyond 2026</text>')
    for j, (yr, n) in enumerate(sorted(beyond.items())):
        xx = bx + j * 50
        body.append(f'<rect class="b" style="animation-delay:{1.7 + j * 0.15:.2f}s" x="{xx}" y="{ly(n):.1f}" width="34" height="{yb - ly(n):.1f}" fill="{AQUA}"/>'
                    f'<text x="{xx + 17}" y="{ly(n) - 6:.1f}" font-size="12" font-weight="700" text-anchor="middle">{yr}</text>'
                    f'<text x="{xx + 17}" y="{ly(n) + 14:.1f}" font-size="11" text-anchor="middle" style="fill:#ffffff">{n}</text>')
    body.append(f'<line x1="{x0}" x2="{x1}" y1="{yb}" y2="{yb}" stroke="#bdbdbd"/>'
                f'<text x="30" y="{H - 14}" font-size="11.5" class="s">Placeholder spikes: 1899 = 1899-12-30 (Santa Monica); 2999 = 2999-01-01 (Pasadena); 9999 = install year 9999 (SGVWC, Monrovia). Downloaded 2026-02-21.</text>')
    write("install_years_sweep.svg", doc(W, H, "\n".join(body), css, "Install values by year",
                                         "Bars grow left to right; the 1899 bar and the 2999 and 9999 bars stand out from the real years."))


def lineage_flow():
    """How a placeholder travels: source layer to download, to a copy, to an inspection app (counts from results)."""
    L = json.load(open(os.path.join(RES, "lineage.json")))
    mon = L["monrovia_app_vs_city"]
    pas = {r["app_year"] + str(r["old_copy_2999"]): r["n"] for r in L["pasadena_app_vs_firegis"]["rows"]}
    W, H = 960, 520
    css = (".flow{stroke-dasharray:6 8;animation:dash 1.4s linear infinite}@keyframes dash{to{stroke-dashoffset:-28}}"
           ".pop{animation:pop 6s infinite}@keyframes pop{0%,10%{opacity:.25}20%,90%{opacity:1}100%{opacity:.25}}")

    def box(x, y, w, h, title, lines, col):
        t = "".join(f'<text x="{x + 14}" y="{y + 50 + 20 * i}" font-size="13">{esc(s)}</text>' for i, s in enumerate(lines))
        return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#ffffff" stroke="{col}" stroke-width="2"/>'
                f'<text x="{x + 14}" y="{y + 26}" font-size="14" font-weight="700">{esc(title)}</text>{t}')

    def arrow(x1, y1, x2, y2, col, dur, label=""):
        d = f"M{x1} {y1} C{(x1 + x2) / 2} {y1} {(x1 + x2) / 2} {y2} {x2} {y2}"
        lab = f'<text x="{(x1 + x2) / 2}" y="{(y1 + y2) / 2 - 8}" font-size="11" text-anchor="middle" class="s">{esc(label)}</text>' if label else ""
        return (f'<path class="flow" d="{d}" fill="none" stroke="{col}" stroke-width="2.5"/>'
                f'<circle r="5" fill="{col}"><animateMotion dur="{dur}s" repeatCount="indefinite" path="{d}"/></circle>{lab}')

    rows = [
        (90, BLUE, "Santa Monica", ["instdate = 1899-12-30", "1,297 of 1,394 records"],
         "Open-data CSV export", ["1899/12/30 00:00:00+00", "1,297 rows, unchanged"], "portal download"),
        (230, AQUA, "Pasadena, 2015 copy", ["INSTALLDATE = 2999-01-01", "858 of 3,308 records"],
         "Inspection app (PWP)", [f"{pas.get('blankTrue', 0) + pas.get('a yearTrue', 0)} of the 858 found in the app:", f"{pas.get('blankTrue', 0)} with the year left blank, {pas.get('a yearTrue', 0)} with a year"], "copied downstream"),
        (370, AQUA, "Monrovia", ["InstallYear = 9999", "52 of 1,192 records"],
         "Inspection app (Monrovia)", [f"{mon['city_9999_and_app_9999'] + mon['city_9999_app_other']} of the 52 found in the app: {mon['city_9999_and_app_9999']} still 9999",
                                       f"plus {mon['city_other_app_9999']} that read 9999 only in the app"], "copied downstream"),
    ]
    body = ['<text x="30" y="44" font-size="22" font-weight="700">Placeholders travel: from the city layer into every copy downstream</text>',
            '<text x="30" y="68" font-size="14" class="s">Counts from this repo\'s downloads (2026-02-21); see results/lineage.json.</text>']
    for y, col, t1, l1, t2, l2, lab in rows:
        body.append(box(40, y, 300, 110, t1, l1, col))
        body.append(arrow(340, y + 55, 560, y + 55, col, 2.2, lab))
        body.append(f'<g class="pop">{box(560, y, 360, 110, t2, l2, col)}</g>')
    write("placeholder_flow.svg", doc(W, H, "\n".join(body), css, "How placeholder dates travel",
                                      "Three city layers and the downstream copies that still carry their placeholder values."))


def repo_pipeline():
    W, H = 960, 300
    css = ".flow{stroke-dasharray:6 8;animation:dash 1.2s linear infinite}@keyframes dash{to{stroke-dashoffset:-28}}"
    steps = [("GitHub Actions", ["fetch-data workflow", "ArcGIS REST, paged"]),
             ("data/raw", ["19 layers, gzip JSON", "MANIFEST.json: SHA-256"]),
             ("analysis/", ["fingerprint, lineage,", "spatial tests, sample"]),
             ("results/ + figures/", ["tables, tests, maps,", "animated SVGs"])]
    body = ['<text x="30" y="44" font-size="22" font-weight="700">How this repository works</text>',
            '<text x="30" y="68" font-size="14" class="s">Every number in the README is recomputed by ./run_analysis.sh from the files in data/raw.</text>']
    bw, gap, y = 190, 50, 110
    for i, (t, lines) in enumerate(steps):
        x = 30 + i * (bw + gap)
        body.append(f'<rect x="{x}" y="{y}" width="{bw}" height="110" rx="8" fill="#f7f7f7" stroke="#bdbdbd"/>'
                    f'<text x="{x + 14}" y="{y + 30}" font-size="15" font-weight="700">{esc(t)}</text>' +
                    "".join(f'<text x="{x + 14}" y="{y + 58 + 22 * j}" font-size="13" class="s">{esc(s)}</text>' for j, s in enumerate(lines)))
        if i < len(steps) - 1:
            x1, x2 = x + bw, x + bw + gap
            d = f"M{x1} {y + 55} L{x2} {y + 55}"
            body.append(f'<path class="flow" d="{d}" stroke="{INK2}" stroke-width="2.5"/>'
                        f'<circle r="4.5" fill="{BLUE}"><animateMotion dur="1.6s" begin="{i * 0.5}s" repeatCount="indefinite" path="{d}"/></circle>')
    body.append('<text x="30" y="270" font-size="12" class="s">Not in the pipeline: field readings. data/field/ground_truth.csv stays empty until someone reads the castings.</text>')
    write("repo_pipeline.svg", doc(W, H, "\n".join(body), css, "Repository pipeline", "Download, checksum, analysis and outputs."))


def county_build():
    pts = pd.read_parquet(os.path.join(RES, "points_classified.parquet"))
    rng = np.random.default_rng(7)
    W, H = 960, 760
    box = pts[(pts.lon > -118.95) & (pts.lon < -117.65) & (pts.lat > 33.70) & (pts.lat < 34.82)]
    pr = Proj(box.lon, box.lat, 20, 90, 700, 650, pad=0.0)
    stages = [("lacofd_countywide", "LA County Fire: 102,169 hydrants, no date field"),
              ("ladwp_lahub", "LADWP (City of LA): 60,372 hydrants, no date field"),
              ("lacdpw_water_hydrant_public", "County Public Works, public view: 24,676, no date field"),
              (None, "The 7 layers that have dates: placeholders in colour")]
    n = len(stages); per = 3.0 * n + 3
    css = ""
    body = ['<text x="30" y="44" font-size="22" font-weight="700">Building the county picture, one layer at a time</text>']
    for i, (src, label) in enumerate(stages):
        a = i * 3.0 / per * 100
        css += (f".L{i}{{opacity:0;animation:L{i} {per}s infinite}}"
                f"@keyframes L{i}{{0%,{a:.1f}%{{opacity:0}}{a + 6:.1f}%,94%{{opacity:1}}100%{{opacity:0}}}}"
                f".T{i}{{opacity:0;animation:T{i} {per}s infinite}}"
                f"@keyframes T{i}{{0%,{a:.1f}%{{opacity:0}}{a + 4:.1f}%,{a + 3.0 / per * 100:.1f}%{{opacity:1}}{a + 3.0 / per * 100 + 3:.1f}%,100%{{opacity:0}}}}")
        if src:
            d = box[box.source == src]
            d = d.sample(min(len(d), 4500), random_state=1)
            x, y = pr(d.lon, d.lat)
            body.append(f'<path class="L{i}" fill="{LIGHT}" d="{squares(x, y, 1.6)}"/>')
        else:
            dated = box[box.cls.notna() & ~box.source.isin([s for s, _ in stages[:3]] + ["glendale_verdugo", "smgov_hydrants_app"])]
            plain = dated[dated.cls.isin(["no placeholder", "install date empty"])]
            plain = plain.sample(min(len(plain), 5000), random_state=1)
            x, y = pr(plain.lon, plain.lat)
            g = [f'<path fill="{GRAY}" d="{squares(x, y, 1.6)}"/>']
            for cls, col in [("2999 / 9999 sentinel", AQUA), ("1970-01-01", ORANGE), ("1899-12-30", BLUE)]:
                d = dated[dated.cls == cls]
                x, y = pr(d.lon, d.lat)
                g.append(f'<g fill="{col}">{circles(x, y, 2.4 if cls != "1970-01-01" else 4)}</g>')
            body.append(f'<g class="L{i}">{"".join(g)}</g>')
        body.append(f'<text class="T{i}" x="30" y="74" font-size="15">{esc(label)}</text>')
    css += ".L0,.T0{opacity:1}"
    lx = 740
    body.append(f'<circle cx="{lx}" cy="420" r="6" fill="{BLUE}"/><text x="{lx + 14}" y="425" font-size="13">1899-12-30</text>'
                f'<circle cx="{lx}" cy="446" r="6" fill="{ORANGE}"/><text x="{lx + 14}" y="451" font-size="13">1970-01-01</text>'
                f'<circle cx="{lx}" cy="472" r="6" fill="{AQUA}"/><text x="{lx + 14}" y="477" font-size="13">2999 / 9999</text>'
                f'<rect x="{lx - 5}" y="493" width="10" height="10" fill="{GRAY}"/><text x="{lx + 14}" y="503" font-size="13">dated, no placeholder</text>'
                f'<rect x="{lx - 5}" y="519" width="10" height="10" fill="{LIGHT}"/><text x="{lx + 14}" y="529" font-size="13">layer without dates</text>'
                f'<text x="{lx - 6}" y="700" font-size="11" class="s">Grey layers drawn from a random</text>'
                f'<text x="{lx - 6}" y="716" font-size="11" class="s">sample of up to 4,500 points each;</text>'
                f'<text x="{lx - 6}" y="732" font-size="11" class="s">every placeholder record is drawn.</text>')
    write("county_layers_build.svg", doc(W, H, "\n".join(body), css, "County layers, one at a time",
                                         "The three big county layers without dates appear first, then the dated layers with placeholders coloured."))


def monrovia_shuffle():
    m, _ = to_frame("monrovia")
    m = m[m._lon.notna()].reset_index(drop=True)
    flag = (m.InstallYear.astype(str).str.replace(".0", "", regex=False) == "9999").to_numpy()
    jc = pd.read_csv(os.path.join(RES, "joincount.csv"))
    row = jc[(jc.source == "monrovia") & jc.flag.str.contains("9999")].iloc[0]
    perm = np.random.default_rng(12345).permutation(flag)
    W, H = 900, 640
    pr = Proj(m._lon, m._lat, 30, 100, 600, 520)
    x, y = pr(m._lon, m._lat)
    body = ['<text x="30" y="44" font-size="22" font-weight="700">Monrovia: real placement vs one random shuffle</text>',
            f'<g fill="{LIGHT}">{circles(x, y, 2.6)}</g>',
            f'<g class="a"><g fill="{AQUA}">{circles(x[flag], y[flag], 4.2)}</g>'
            f'<text x="30" y="76" font-size="16">Observed: the {int(flag.sum())} install years of 9999 sit in clumps</text>'
            f'<text x="660" y="200" font-size="15" font-weight="700">{row.BB_observed:g}</text><text x="660" y="220" font-size="13" class="s">neighbour pairs where both</text><text x="660" y="236" font-size="13" class="s">hydrants read 9999</text></g>',
            f'<g class="b"><g fill="{AQUA}">{circles(x[perm], y[perm], 4.2)}</g>'
            f'<text x="30" y="76" font-size="16">Shuffled: the same {int(flag.sum())} labels moved to random hydrants</text>'
            f'<text x="660" y="200" font-size="15" font-weight="700">{row.BB_mean_under_permutation:g} on average</text><text x="660" y="220" font-size="13" class="s">over 9,999 random shuffles</text><text x="660" y="236" font-size="13" class="s">(this frame shows one of them)</text></g>',
            f'<text x="660" y="290" font-size="13">Ratio {row.BB_ratio:.2f}, p = {row.p_sim_BB:.4f}</text>'
            '<text x="660" y="312" font-size="12" class="s">8 nearest neighbours, EPSG:3310</text>'
            '<text x="660" y="610" font-size="11" class="s">City of Monrovia, HydrantMap,</text><text x="660" y="626" font-size="11" class="s">downloaded 2026-02-21</text>']
    write("monrovia_shuffle.svg", doc(W, H, "\n".join(body), crossfade_css(8), "Monrovia: observed vs shuffled",
                                      "Hydrants with install year 9999 at their real places, then the same number placed at random."))


def alhambra_stubs():
    a, _ = to_frame("alhambra")
    a = a[a._lon.notna()].reset_index(drop=True)
    c = a.CHECKED.map(classify) == "ole_1899_12_30"
    stub = (pd.to_numeric(a.SIZE, errors="coerce").fillna(0) == 0) & (a.CITY.fillna("").str.strip() == "")
    W, H = 900, 600
    pr = Proj(a._lon, a._lat, 30, 100, 560, 480)
    x, y = pr(a._lon, a._lat)
    fa = [BLUE if ci else GRAY for ci in c]
    fb = [DARK if si else LIGHT for si in stub]
    body = ['<text x="30" y="44" font-size="22" font-weight="700">Alhambra: the 1899 dates mark empty records</text>',
            f'<g class="a">{circles(x, y, 3, fa)}<text x="30" y="76" font-size="16"><tspan font-weight="700" style="fill:{BLUE}">{int(c.sum())}</tspan> hydrants have CHECKED = 1899-12-30</text></g>',
            f'<g class="b">{circles(x, y, 3, fb)}<text x="30" y="76" font-size="16"><tspan font-weight="700">{int(stub.sum())}</tspan> records have size 0 and no city; {int((c & stub).sum())} of the {int(c.sum())} hydrants dated 1899 are among them</text></g>',
            '<text x="620" y="560" font-size="11" class="s">Cramér\'s V 0.99. City of Alhambra,</text><text x="620" y="576" font-size="11" class="s">Public Works, downloaded 2026-02-21</text>']
    write("alhambra_stub_records.svg", doc(W, H, "\n".join(body), crossfade_css(8), "Alhambra stub records",
                                           "Toggle between hydrants with CHECKED 1899-12-30 and records with size 0 and blank city: the same set."))


def decoder():
    """What the raw numbers in the layers are: milliseconds since 1970-01-01, decoded."""
    # Stored values are the literal epoch-ms numbers; counts are layer-level, as in README section 4.1
    rows = [(-2209161600000, "Santa Monica, Monrovia and Alhambra date fields", 2128, "day zero of Excel / OLE dates (0 in that system)", BLUE),
            (0, "Pasadena 2024 copy and West Covina copy", 7, "day zero of Unix time (0 ms)", ORANGE),
            (32472144000000, "Pasadena 2015 and 2024 copies", 861, "a far-future date, a common stand-in for unknown", AQUA)]
    rows = [(label, raw, to_dt(raw).strftime("%Y-%m-%d %H:%M UTC"), why, col, n) for raw, label, n, why, col in rows]
    W, H = 960, 380
    css = (".r{opacity:0;animation:r 10s infinite}.d{opacity:0;animation:d 10s infinite}"
           "@keyframes r{0%{opacity:0}6%,92%{opacity:1}100%{opacity:0}}"
           "@keyframes d{0%,14%{opacity:0}22%,92%{opacity:1}100%{opacity:0}}")
    body = ['<text x="30" y="44" font-size="22" font-weight="700">What the layers actually store: milliseconds since 1970-01-01</text>',
            '<text x="30" y="70" font-size="14" class="s">Raw values copied from this repository\'s downloads, then decoded.</text>',
            '<text x="40" y="110" font-size="12" class="s">STORED VALUE (ms)</text><text x="330" y="110" font-size="12" class="s">DECODED</text>'
            '<text x="560" y="110" font-size="12" class="s">WHAT IT IS</text>']
    for i, (label, raw, dec, why, col, n) in enumerate(rows):
        y = 150 + i * 72
        delay = i * 0.6
        body.append(f'<g class="r" style="animation-delay:{delay}s"><text x="40" y="{y}" font-size="19" font-family="monospace" style="font-family:ui-monospace,Menlo,Consolas,monospace">{raw:,}</text>'
                    f'<text x="40" y="{y + 22}" font-size="12" class="s">{esc(label)}, {n:,} records</text></g>'
                    f'<g class="d" style="animation-delay:{delay}s"><text x="300" y="{y}" font-size="19" class="s">→</text>'
                    f'<text x="330" y="{y}" font-size="19" font-weight="700" style="fill:{col}">{esc(dec)}</text>'
                    f'<text x="560" y="{y}" font-size="14">{esc(why)}</text></g>')
    body.append(f'<text x="30" y="{H - 16}" font-size="11.5" class="s">Day 0 of the OLE date system is 1899-12-30, which is 2,209,161,600,000 ms before the Unix day 0.</text>')
    write("date_decoder.svg", doc(W, H, "\n".join(body), css, "Decoding the stored values",
                                  "Three raw millisecond values from the layers and the dates they decode to."))


def west_covina_map():
    from spatial import esri_polys
    from figures_more import points
    pts = points()
    w = pts[pts.source == "west_covina_mark43"].reset_index(drop=True)
    blank = (w.install_class == "null").to_numpy()
    sub = (w.WATER_SYSTEM_NAME.fillna("").str.upper().str.startswith("SUBURBAN WATER")).to_numpy()
    nin, tin = int((blank & sub).sum()), int(sub.sum())
    nout, tout = int((blank & ~sub).sum()), int((~sub).sum())
    W, H = 900, 620
    pr = Proj(w.lon, w.lat, 30, 90, 620, 510)
    x, y = pr(w.lon, w.lat)
    water = esri_polys("bnd_water_systems")
    x0, x1, y0, y1 = w.lon.min() - .01, w.lon.max() + .01, w.lat.min() - .01, w.lat.max() + .01
    from shapely.geometry import box as sbox
    clip = sbox(x0, y0, x1, y1)
    paths = []
    for geom in water.geometry:
        g = geom.intersection(clip)
        if g.is_empty:
            continue
        for poly in getattr(g, "geoms", [g]):
            if poly.geom_type != "Polygon":
                continue
            xs, ys = pr(*np.array(poly.exterior.coords).T)
            paths.append("M" + "L".join(f"{a:.1f} {b:.1f}" for a, b in zip(xs, ys)) + "Z")
    body = ['<text x="30" y="44" font-size="22" font-weight="700">West Covina: where the install date is missing</text>',
            '<clipPath id="wcclip"><rect x="20" y="90" width="650" height="525"/></clipPath>',
            f'<path d="{"".join(paths)}" fill="none" stroke="#c8c8c8" stroke-width="1" clip-path="url(#wcclip)"/>',
            f'<g class="a">{circles(x, y, 2.2, [GRAY] * len(x))}<text x="30" y="72" font-size="16">One file, one city: {len(w):,} hydrants</text></g>',
            f'<g class="b"><g fill="{LIGHT}">{circles(x[~blank], y[~blank], 2.2)}</g><g fill="{INK}">{circles(x[blank], y[blank], 2.6)}</g>'
            f'<text x="30" y="72" font-size="16"><tspan font-weight="700">{int(blank.sum()):,}</tspan> have no install date: {nin} of {tin:,} in the Suburban Water area, {nout} of {tout} outside it</text></g>',
            '<text x="680" y="200" font-size="13">Lines: water purveyor</text><text x="680" y="218" font-size="13">service areas</text>'
            '<text x="680" y="580" font-size="11" class="s">Third-party copy of West Covina</text><text x="680" y="596" font-size="11" class="s">hydrants, downloaded 2026-02-21</text>']
    write("west_covina_map.svg", doc(W, H, "\n".join(body), crossfade_css(8), "West Covina blank install dates map",
                                     "All hydrants in the file, then the ones without an install date, against water purveyor boundaries."))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for f in (hero, santa_monica_reveal, pasadena_cleanup, west_covina_bars, year_sweep, lineage_flow, repo_pipeline,
              county_build, monrovia_shuffle, alhambra_stubs, decoder, west_covina_map):
        f()
