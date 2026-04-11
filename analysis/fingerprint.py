"""Scan every date field and every installation-year field of every downloaded hydrant layer.

Outputs
  results/date_fields.csv     one row per source x field: class counts and the most common exact values
  results/load_dates.csv      the most common record-creation dates per source (bulk loads / migrations)
  results/per_record.parquet  one row per hydrant: coordinates, install-date class, and which
                              placeholder values appear in any of its non-system date fields
Layers whose registry entry has "exclude" are skipped (reason printed).
"""
import collections, os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from load import registry, to_frame, field_types, YEAR_FIELDS, ROOT
from ghostdates import classify, classify_year, to_dt

OUT = os.path.join(ROOT, "results")
SYSTEM_HINTS = ("creat", "modif", "edit", "updat", "last_edi", "adddttm", "moddttm", "recorded_at", "gps", "fixdatetime", "esrignss")
ID_COLS = ("facilityid", "facility_id", "hydrant_no", "hydrantid", "point_no")


def role_of(name):
    n = name.lower()
    if any(h in n for h in ("inst", "yearinstal", "ins_year")) and "warrant" not in n:
        return "install"
    if any(h in n for h in SYSTEM_HINTS):
        return "system"
    return "maintenance"


def fmt_date(v):
    return to_dt(int(v)).strftime("%Y-%m-%d %H:%M")


def main():
    os.makedirs(OUT, exist_ok=True)
    rows, recs, loads = [], [], []
    for e in registry():
        if e.get("role") != "hydrants":
            continue
        if e.get("exclude"):
            print("excluded", e["slug"], "-", e["exclude"]); continue
        df, meta = to_frame(e["slug"])
        if df is None:
            print("missing", e["slug"]); continue
        ft = field_types(meta)
        n = len(df)
        flags = {k: pd.Series(False, index=df.index) for k in ("f_1899", "f_1970", "f_1900", "f_future", "f_9999")}
        install_candidates = []
        for name, typ in ft.items():
            if name not in df.columns:
                continue
            kind = "date" if typ == "Date" else ("year" if name.lower() in YEAR_FIELDS else None)
            if not kind:
                continue
            # a bare "year" column in the inspection app is probably install year but is not labelled
            role = "year (unlabelled)" if name.lower() == "year" else role_of(name)
            vals = df[name]
            cls = vals.map(classify) if kind == "date" else vals.map(classify_year)
            cnt = collections.Counter(cls)
            nonnull = [v for v in vals.tolist() if v is not None and v == v and str(v).strip() != ""]
            top = collections.Counter(nonnull).most_common(5)
            f = fmt_date if kind == "date" else str
            rows.append({"source": e["slug"], "official": e.get("official"), "field": name,
                         "kind": kind, "role": role, "n": n, "n_nonnull": len(nonnull), **{c: cnt.get(c, 0) for c in cnt},
                         "top5": "; ".join(f"{f(v)} x{k}" for v, k in top)})
            if role != "system":
                flags["f_1899"] |= cls.isin({"ole_1899_12_30", "year_1899"})
                flags["f_1970"] |= cls.eq("unix_1970_01_01")  # a bare year 1970 can be real; see year heaping
                flags["f_1900"] |= cls.isin({"jan1_1900", "year_1900"})
                flags["f_future"] |= cls.eq("far_future")
                flags["f_9999"] |= cls.eq("year_9999")
            if role == "install":
                install_candidates.append((kind == "date", len(nonnull), name, kind, cls))
            if role == "system" and kind == "date" and len(nonnull):
                days = vals.dropna().map(lambda v: to_dt(int(v)).strftime("%Y-%m-%d"))
                for d, k in collections.Counter(days).most_common(3):
                    loads.append({"source": e["slug"], "field": name, "date": d, "n": k, "share_of_records": round(k / n, 4)})
        oid = meta.get("objectIdField")
        idc = [c for c in df.columns if c.lower() in ID_COLS]
        sub = pd.DataFrame({"source": e["slug"], "official": bool(e.get("official")),
                            "object_id": df[oid] if oid in df.columns else df.index,
                            "facility_id": df[idc[0]] if idc else None,
                            "lon": df["_lon"], "lat": df["_lat"], **flags})
        if install_candidates:
            # prefer a real date field, then the best-filled one
            _, _, name, kind, cls = sorted(install_candidates, key=lambda t: (t[0], t[1]), reverse=True)[0]
            sub["install_field"] = name
            sub["install_raw"] = df[name].astype("string")
            sub["install_class"] = cls.values
        else:
            sub["install_field"] = None; sub["install_raw"] = None; sub["install_class"] = "no_field"
        recs.append(sub)
    t = pd.DataFrame(rows)
    t.to_csv(os.path.join(OUT, "date_fields.csv"), index=False)
    pd.DataFrame(loads).to_csv(os.path.join(OUT, "load_dates.csv"), index=False)
    per = pd.concat(recs, ignore_index=True)
    for c in ("facility_id", "install_raw", "install_field"):
        per[c] = per[c].astype("string")
    per.to_parquet(os.path.join(OUT, "per_record.parquet"), index=False)
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_colwidth", 60)
    print(t[t.n_nonnull > 0].drop(columns=["top5"]).fillna("").to_string())
    print(per.groupby(["source", "install_field", "install_class"], dropna=False).size().to_string())
    print(per.groupby("source")[["f_1899", "f_1970", "f_1900", "f_future", "f_9999"]].sum().to_string())
    print(pd.DataFrame(loads).to_string())


if __name__ == "__main__":
    main()
