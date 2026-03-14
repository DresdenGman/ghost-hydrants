"""Classify raw date values (epoch milliseconds, as served by ArcGIS REST) into
placeholder 'ghost' classes versus plausible real dates.

Epoch zeros are matched within +/-14 h because a zero written in local time and
served in UTC (or the reverse) moves by the UTC offset: Unix zero rendered in
Pacific time is 1969-12-31 16:00.
"""
import datetime as dt

DAY = 86_400_000
H14 = 14 * 3_600_000
EPOCHS = {  # name -> UTC epoch ms of that system's day zero
    "ole_1899_12_30": -2_209_161_600_000,   # OLE Automation / Excel(1900 system, Lotus bug) / Esri file-gdb date 0
    "unix_1970_01_01": 0,                   # POSIX time 0
    "jan1_1900": -2_208_988_800_000,        # Excel day 1, SQL smalldatetime min, many 'unknown' defaults
    "sqlserver_1753_01_01": -6_847_804_800_000,  # SQL Server datetime minimum
    "win_filetime_1601_01_01": -11_644_473_600_000,
    "dotnet_0001_01_01": -62_135_596_800_000,
}
CLASS_ORDER = ["ole_1899_12_30", "unix_1970_01_01", "jan1_1900", "far_future", "sqlserver_1753_01_01",
               "win_filetime_1601_01_01", "dotnet_0001_01_01", "decade_jan1", "year_only_jan1",
               "precise", "null"]
LABEL = {
    "ole_1899_12_30": "1899-12-30 (OLE / Excel zero)",
    "unix_1970_01_01": "1970-01-01 (Unix zero)",
    "jan1_1900": "1900-01-01",
    "sqlserver_1753_01_01": "1753-01-01 (SQL Server min)",
    "win_filetime_1601_01_01": "1601-01-01 (Windows FILETIME zero)",
    "dotnet_0001_01_01": "0001-01-01 (.NET min)",
    "far_future": "Far-future sentinel (e.g. 2999-01-01)",
    "decade_jan1": "Jan 1 of a round decade (1950, 1960 ...)",
    "year_only_jan1": "Jan 1 of another year (year-only precision)",
    "precise": "Other specific date",
    "null": "Null (left empty)",
}
GHOST = {"ole_1899_12_30", "unix_1970_01_01", "jan1_1900", "far_future", "sqlserver_1753_01_01",
         "win_filetime_1601_01_01", "dotnet_0001_01_01"}


def to_dt(ms):
    return dt.datetime(1970, 1, 1) + dt.timedelta(milliseconds=ms)


def local_midnight_jan1(ms):
    """True if the instant is Jan 1 00:00 in UTC or in any offset within +/-14h."""
    for off_h in range(-14, 15):
        d = to_dt(ms + off_h * 3_600_000)
        if d.month == 1 and d.day == 1 and d.hour == 0 and d.minute == 0:
            return d.year
    return None


def classify(ms):
    if ms is None or ms != ms:  # None or NaN (pandas turns missing ints into NaN)
        return "null"
    ms = int(ms)
    for name, z in EPOCHS.items():
        if abs(ms - z) <= H14:
            return name
    if to_dt(ms).year >= 2100:
        return "far_future"
    y = local_midnight_jan1(ms)
    if y is not None:
        return "decade_jan1" if y % 10 == 0 else "year_only_jan1"
    return "precise"


def classify_year(v):
    """Classify a year stored as an integer or text (InstallYear, YearInstalled ...)."""
    if v is None or (isinstance(v, float) and v != v):
        return "null"
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = str(v).strip()
    if s == "" or s.lower() in {"none", "null", "unknown", "unk", "n/a", "na"}:
        return "null"
    digits = "".join(ch for ch in s if ch.isdigit())
    if len(digits) < 4:
        return "year_zero" if digits in {"0", "00", "000"} else "unparseable"
    y = int(digits[:4]) if len(digits) >= 4 else None
    if y == 1899:
        return "year_1899"
    if y == 1900:
        return "year_1900"
    if y == 1970:
        return "year_1970"
    if y == 9999:
        return "year_9999"
    if y < 1850 or y > 2030:
        return "implausible"
    return "decade_year" if y % 10 == 0 else "other_year"
