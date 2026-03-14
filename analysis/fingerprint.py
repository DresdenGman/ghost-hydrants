"""Scan every date field and every installation-year field of every downloaded hydrant layer.

Writes results/date_fields.csv (one row per source x field with class counts and the
five most common exact values) and results/per_record.parquet (one row per hydrant with
its install-date class, used by the spatial tests, figures and field sample).
"""
import collections, json, os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from load import registry, to_frame, field_types, YEAR_FIELDS, ROOT
from ghostdates import classify, classify_year, to_dt, CLASS_ORDER

OUT = os.path.join(ROOT, "results")
INSTALL_HINTS = ("inst", "yearinstal", "ins_year")


def is_install(name):
    n = name.lower()
    return any(h in n for h in INSTALL_HINTS) and "warrant" not in n


def main():
    os.makedirs(OUT, exist_ok=True)
    rows, recs = [], []
    for e in registry():
        if e.get("role") != "hydrants":
            continue
        df, meta = to_frame(e["slug"])
        if df is None:
            print("missing", e["slug"]); continue
        ft = field_types(meta)
        install_col = None
        for name, typ in ft.items():
            if name not in df.columns:
                continue
            kind = "date" if typ == "Date" else ("year" if name.lower() in YEAR_FIELDS else None)
            if not kind:
                continue
            vals = df[name].tolist()
            cls = [classify(v) if kind == "date" else classify_year(v) for v in vals]
            cnt = collections.Counter(cls)
            top = collections.Counter(v for v in vals if v is not None).most_common(5)
            fmt = (lambda v: to_dt(v).strftime("%Y-%m-%d %H:%M")) if kind == "date" else str
            rows.append({"source": e["slug"], "official": e.get("official"), "field": name, "kind": kind,
                         "install_field": is_install(name), "n": len(vals), **{c: cnt.get(c, 0) for c in sorted(cnt)},
                         "top5": "; ".join(f"{fmt(v)} x{n}" for v, n in top)})
            if is_install(name) and kind == "date" and install_col is None:
                install_col = name
        if install_col is None:  # fall back to a year field
            for name in ft:
                if name in df.columns and name.lower() in YEAR_FIELDS and is_install(name):
                    install_col = name; break
        sub = pd.DataFrame({"source": e["slug"], "official": e.get("official"),
                            "object_id": df[meta.get("objectIdField") or df.columns[1]] if (meta.get("objectIdField") in df.columns) else df.index,
                            "lon": df["_lon"], "lat": df["_lat"]})
        if install_col:
            kind = "date" if ft[install_col] == "Date" else "year"
            sub["install_field"] = install_col
            sub["install_raw"] = df[install_col]
            sub["install_class"] = [classify(v) if kind == "date" else classify_year(v) for v in df[install_col]]
        else:
            sub["install_field"] = None; sub["install_raw"] = None; sub["install_class"] = "no_field"
        recs.append(sub)
    t = pd.DataFrame(rows)
    t.to_csv(os.path.join(OUT, "date_fields.csv"), index=False)
    per = pd.concat(recs, ignore_index=True)
    per["install_raw"] = per["install_raw"].astype("string")
    per.to_parquet(os.path.join(OUT, "per_record.parquet"), index=False)
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_colwidth", 80)
    print(t.drop(columns=["top5"]).to_string())
    print(per.groupby(["source", "install_field", "install_class"], dropna=False).size().to_string())


if __name__ == "__main__":
    main()
