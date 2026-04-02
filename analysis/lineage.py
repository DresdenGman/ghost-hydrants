"""Follow the same hydrant through different published copies (pipelines).

A. Pasadena: the FireGIS layer (last edited 2015) vs the WHydrant layer (edited through 2024),
   joined on FACILITYID. Where the old copy says 2999-01-01, what does the new copy say, and when
   was that record last modified?
B. The multi-agency hydrant inspection app layer vs each city's own GIS layer, joined on the
   app's facilityCode = the city's FACILITYID: does a 9999 'unknown year' travel with the hydrant?
Writes results/lineage.json and results/lineage_pasadena_backfill.csv.
"""
import collections, json, os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from load import to_frame, ROOT
from ghostdates import to_dt, classify

OUT = os.path.join(ROOT, "results")


def uniq(df, key):
    df = df.dropna(subset=[key])
    df = df[df[key].astype(str).str.strip() != ""]
    return df.drop_duplicates(key, keep=False)


def year(v):
    return to_dt(int(v)).year if v == v and v is not None else None


def day(v):
    return to_dt(int(v)).strftime("%Y-%m-%d") if v == v and v is not None else None


def main():
    res = {}
    wh, _ = to_frame("pasadena_whydrant"); fg, _ = to_frame("pasadena_firegis")
    res["pasadena_layers"] = {
        "whydrant_rows": len(wh), "firegis_rows": len(fg),
        "whydrant_max_modified": str(to_dt(int(wh.MODIFIEDDATE.max())).date()),
        "firegis_max_modified": str(to_dt(int(fg.MODIFIEDDATE.max())).date()),
        "whydrant_2999": int((wh.INSTALLDATE.map(year) == 2999).sum()),
        "firegis_2999": int((fg.INSTALLDATE.map(year) == 2999).sum())}
    m = uniq(wh, "FACILITYID").merge(uniq(fg, "FACILITYID"), on="FACILITYID", suffixes=("_new", "_old"))
    old_ph = m[m.INSTALLDATE_old.map(year) == 2999].copy()
    old_ph["new_install"] = old_ph.INSTALLDATE_new.map(day)
    old_ph["new_install_class"] = old_ph.INSTALLDATE_new.map(classify)
    old_ph["new_modified"] = old_ph.MODIFIEDDATE_new.map(day)
    old_ph[["FACILITYID", "new_install", "new_install_class", "new_modified"]].to_csv(
        os.path.join(OUT, "lineage_pasadena_backfill.csv"), index=False)
    same = m[m.INSTALLDATE_old.map(year) != 2999]
    res["pasadena_join"] = {
        "matched_unique_facility_ids": len(m),
        "old_copy_2999": len(old_ph),
        "of_those_new_copy_class": dict(collections.Counter(old_ph.new_install_class)),
        "of_those_new_copy_last_modified_top": collections.Counter(old_ph.new_modified).most_common(5),
        "new_copy_years_of_backfilled_quartiles": old_ph.INSTALLDATE_new.map(year).quantile([0, .25, .5, .75, 1]).tolist(),
        "other_hydrants_same_install_date_in_both": round(float((same.INSTALLDATE_old == same.INSTALLDATE_new).mean()), 4),
        "whydrant_modified_top": collections.Counter(wh.MODIFIEDDATE.map(day)).most_common(3),
        "createddate_top_both": [collections.Counter(wh.CREATEDDATE.map(day)).most_common(1), collections.Counter(fg.CREATEDDATE.map(day)).most_common(1)]}

    app, _ = to_frame("smgov_hydrants_app")
    res["app_by_department"] = dict(collections.Counter(app.waterDepartment.fillna("(blank)")))
    res["app_year_9999_by_department"] = dict(collections.Counter(app[app.year == "9999"].waterDepartment.fillna("(blank)")))
    mon, _ = to_frame("monrovia")
    a = uniq(app[app.waterDepartment == "Monrovia"], "facilityCode")
    j = a.merge(uniq(mon, "FacilityID"), left_on="facilityCode", right_on="FacilityID")
    ja, jc = j.year.fillna("(blank)") == "9999", j.InstallYear.fillna("(blank)") == "9999"
    res["monrovia_app_vs_city"] = {"matched": len(j),
                                   "city_9999_and_app_9999": int((ja & jc).sum()), "city_9999_app_other": int((~ja & jc).sum()),
                                   "city_other_app_9999": int((ja & ~jc).sum()), "neither": int((~ja & ~jc).sum()),
                                   "same_year_string": round(float((j.year == j.InstallYear).mean()), 4)}
    p = uniq(app[app.waterDepartment == "PWP"], "facilityCode")
    jp = p.merge(uniq(fg, "FACILITYID"), left_on="facilityCode", right_on="FACILITYID")
    jp["old2999"] = jp.INSTALLDATE.map(year) == 2999
    jp["app_year"] = jp.year.fillna("(blank)")
    jp["app_class"] = jp.app_year.map(lambda s: "9999" if s == "9999" else ("blank" if s == "(blank)" else "a year"))
    res["pasadena_app_vs_firegis"] = {"matched": len(jp), "rows": [
        {"old_copy_2999": bool(k[0]), "app_year": k[1], "n": int(v)} for k, v in jp.groupby(["old2999", "app_class"]).size().items()]}
    jn = p.merge(uniq(wh, "FACILITYID"), left_on="facilityCode", right_on="FACILITYID")
    jn["new_year"] = jn.INSTALLDATE.map(year)
    ok = jn[jn.year.notna() & (jn.year != "9999")]
    res["pasadena_app_vs_whydrant_year_agreement"] = {"matched_with_app_year": len(ok),
        "share_same_year": round(float((ok.year.astype(int) == ok.new_year).mean()), 4)}
    json.dump(res, open(os.path.join(OUT, "lineage.json"), "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
