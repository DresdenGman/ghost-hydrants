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
GHOST_INSTALL = {"ole_1899_12_30", "unix_1970_01_01", "jan1_1900", "year_1899", "year_1900", "year_1970"}


def main():
    per = pd.read_parquet(os.path.join(ROOT, "results", "per_record.parquet"))
    pool = per[per.install_class.isin(GHOST_INSTALL) & per.official.fillna(False).astype(bool)
               & per.lon.notna() & per.lat.notna()].copy()
    pool = pool.sort_values(["source", "object_id"]).reset_index(drop=True)
    rng = np.random.default_rng(SEED)
    order = rng.permutation(len(pool))
    pick = pool.iloc[order[:25]].copy()
    pick["sample_rank"] = range(1, len(pick) + 1)

    def human(r):
        try:
            return to_dt(int(r)).strftime("%Y-%m-%d %H:%M UTC")
        except Exception:  # noqa: BLE001
            return r
    pick["db_install_value"] = pick.install_raw.map(human)
    cols = ["sample_rank", "source", "object_id", "lat", "lon", "install_field", "install_raw", "db_install_value", "install_class"]
    d = os.path.join(ROOT, "data", "field")
    os.makedirs(d, exist_ok=True)
    pick.iloc[:15][cols].to_csv(os.path.join(d, "sample_15.csv"), index=False, float_format="%.6f")
    pick.iloc[15:][cols].to_csv(os.path.join(d, "sample_reserve.csv"), index=False, float_format="%.6f")
    print(f"pool={len(pool)} seed={SEED}")
    print(pick[cols].to_string(index=False))


if __name__ == "__main__":
    main()
