"""Santa Monica: a year written in the serial-number field ('YR 1984') for most hydrants.

The field is named serial__ but most values read 'YR <four digits>'. We read that as a year
marking recorded by crews (most likely the year cast on the hydrant body); the layer does not
document it, so this is an inference. It lets us ask, without fieldwork: how old are the hydrants
whose install date says 1899-12-30?
Writes results/santa_monica_serial_years.csv, results/hidden_years.json and figures/fig3_santa_monica_serial_years.png.
"""
import json, os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(__file__))
from load import to_frame, ROOT
from ghostdates import classify, to_dt

BLUE, GRAY, INK, INK2 = "#257de0", "#9a9a9a", "#191919", "#666666"


def main():
    r, _ = to_frame("santa_monica")
    r["install_class"] = r.instdate.map(classify)
    r["serial_year"] = r.serial__.fillna("").str.extract(r"YR\.?\s*(\d{4})")[0].astype(float)
    r.loc[(r.serial_year < 1850) | (r.serial_year > 2026), "serial_year_note"] = "implausible, excluded"
    ok = r.serial_year.between(1850, 2026)
    ghost = r.install_class == "ole_1899_12_30"
    both = r[ok & ~ghost & r.instdate.notna()].copy()
    both["install_year"] = both.instdate.map(lambda v: to_dt(int(v)).year)
    both["install_minus_serial"] = both.install_year - both.serial_year
    out = r[["objectid_1", "facilityid", "manufacturer", "install_class", "serial__", "serial_year", "serial_year_note"]]
    out.to_csv(os.path.join(ROOT, "results", "santa_monica_serial_years.csv"), index=False)
    gy = r.loc[ok & ghost, "serial_year"]
    res = {"records": len(r), "install_1899": int(ghost.sum()),
           "install_1899_with_serial_year": int((ok & ghost).sum()),
           "install_1899_serial_year_quantiles": gy.quantile([0, .1, .25, .5, .75, .9, 1]).tolist(),
           "install_1899_serial_year_before_1950": int((gy < 1950).sum()),
           "real_install_with_serial_year": len(both),
           "install_minus_serial_median": float(both.install_minus_serial.median()),
           "install_minus_serial_share_ge_0": round(float((both.install_minus_serial >= 0).mean()), 3),
           "install_minus_serial_share_within_1y": round(float((both.install_minus_serial.abs() <= 1).mean()), 3),
           "implausible_serial_years": r.loc[r.serial_year.notna() & ~ok, "serial__"].tolist()}
    json.dump(res, open(os.path.join(ROOT, "results", "hidden_years.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))

    fig, ax = plt.subplots(figsize=(8, 3.4), dpi=200)
    yrs = np.arange(1915, 2021)
    c = gy.astype(int).value_counts().reindex(yrs, fill_value=0)
    ax.bar(yrs, c.values, width=0.8, color=BLUE, lw=0)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color("#bdbdbd"); ax.spines["bottom"].set_color("#bdbdbd")
    ax.tick_params(colors=INK2); ax.set_ylabel("hydrants", color=INK2)
    ax.grid(axis="y", color="#e6e6e6", lw=0.6); ax.set_axisbelow(True)
    ax.set_title(f"The {int((ok & ghost).sum()):,} Santa Monica hydrants dated 1899-12-30 that carry a 'YR' year in their serial field",
                 loc="left", fontsize=9.5, color=INK)
    ax.text(0, -0.22, f"Median year {gy.median():.0f}; {int((gy < 1950).sum())} before 1950. The install-date field says 1899-12-30 for all of them. "
            "Source: City of Santa Monica, Water_Network_Public, downloaded 2026-02-21.\n'YR' values read as a year marking; the layer does not document the field.",
            transform=ax.transAxes, fontsize=7, color=INK2, va="top")
    fig.savefig(os.path.join(ROOT, "figures", "fig3_santa_monica_serial_years.png"), bbox_inches="tight", facecolor="white")


if __name__ == "__main__":
    main()
