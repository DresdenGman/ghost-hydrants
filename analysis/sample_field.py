"""Draw the reproducible ground-truth sample: 15 hydrants (+10 reserves) whose database
installation date is a placeholder (1899-12-30, 1970-01-01 or 1900-01-01).

Only hydrants from official agency layers, with coordinates, are eligible. The draw is a
plain random sample with a fixed seed, so anyone re-running this gets the same list.
Nobody has visited these hydrants yet; data/field/ground_truth.csv is empty on purpose.
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from load import ROOT
from ghostdates import to_dt

SEED = 20261215
GHOST_INSTALL = {"ole_1899_12_30", "unix_1970_01_01", "jan1_1900", "far_future", "year_1899", "year_1900", "year_9999"}
# a bare year 1970 is not a placeholder here: it shows no spike against 1969/1971 (see README)


def main():
    per = pd.read_parquet(os.path.join(ROOT, "results", "per_record.parquet"))
    pool = per[per.install_class.isin(GHOST_INSTALL) & per.official.fillna(False).astype(bool)
               & per.lon.notna() & per.lat.notna()].copy()
    pool = pool.sort_values(["source", "object_id"]).reset_index(drop=True)
    rng = np.random.default_rng(SEED)
    order = rng.permutation(len(pool))
    pick = pool.iloc[order[:25]].copy()
    pick["sample_rank"] = range(1, len(pick) + 1)

    def human(row):
        if row.install_class in ("year_9999", "year_1899", "year_1900", "year_1970", "year_zero", "other_year", "decade_year", "implausible"):
            return f"year {row.install_raw}"
        return to_dt(int(float(row.install_raw))).strftime("%Y-%m-%d %H:%M UTC")
    pick["db_install_value"] = pick.apply(human, axis=1)
    bf = pd.read_csv(os.path.join(ROOT, "results", "lineage_pasadena_backfill.csv"), dtype=str)
    pick = pick.merge(bf.rename(columns={"FACILITYID": "facility_id", "new_install": "pasadena_2024_copy_install"})[["facility_id", "pasadena_2024_copy_install"]],
                      on="facility_id", how="left")
    sy = pd.read_csv(os.path.join(ROOT, "results", "santa_monica_serial_years.csv"), dtype={"facilityid": str})
    sy = sy[sy.serial_year.between(1850, 2026)].drop_duplicates("facilityid", keep=False)
    pick = pick.merge(sy.rename(columns={"facilityid": "facility_id", "serial_year": "santa_monica_serial_year"})[["facility_id", "santa_monica_serial_year"]],
                      on="facility_id", how="left")
    pick.loc[pick.source != "santa_monica", "santa_monica_serial_year"] = None
    pick["santa_monica_serial_year"] = pick.santa_monica_serial_year.astype("Int64")
    cols = ["sample_rank", "source", "object_id", "facility_id", "lat", "lon", "install_field", "install_raw", "db_install_value", "install_class", "pasadena_2024_copy_install", "santa_monica_serial_year"]
    d = os.path.join(ROOT, "data", "field")
    os.makedirs(d, exist_ok=True)
    pick.iloc[:15][cols].to_csv(os.path.join(d, "sample_15.csv"), index=False, float_format="%.6f")
    pick.iloc[15:][cols].to_csv(os.path.join(d, "sample_reserve.csv"), index=False, float_format="%.6f")
    print(f"pool={len(pool)} seed={SEED}", pool.groupby(["source", "install_class"]).size().to_dict())
    print(pick[cols].to_string(index=False))


if __name__ == "__main__":
    main()
