"""Recover historical copies of the LA County hydrant download from the Internet Archive.

In 2012 the county eGIS portal posted a hydrant shapefile; a reader comment on that post
(seanmaday) reported "lots of entries from the years 1899 and 1970" in its install/test date
fields. Today's county layer has no date fields at all. This script lists every archived
file under the old portal's upload folder whose name mentions hydrant, then downloads the
raw archived bytes (id_ mode) with SHA-256 provenance.
Output: data/raw/wayback/cdx.json, data/raw/wayback/<timestamp>_<name>, MANIFEST.json
"""
import hashlib, json, os, re, sys, time, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from arcgis import get_bytes

CDX = "https://web.archive.org/cdx/search/cdx"
EXACT = ["egis3.lacounty.gov/dataportal/wp-content/uploads/2012/05/hydrants_lacofire.zip",
         "egis3.lacounty.gov/dataportal/wp-content/uploads/ShapefilePackages/FIRE_HYDRANTS.zip"]
PREFIXES = ["egis3.lacounty.gov/dataportal/wp-content/uploads/",
            "egis3.lacounty.gov/dataportal/2012/05/23/los-angeles-county-fire-hydrant-layer/"]


def cdx(prefix, match="prefix"):
    q = urllib.parse.urlencode({"url": prefix, "matchType": match, "output": "json",
                                "fl": "timestamp,original,mimetype,statuscode,length,digest",
                                "collapse": "digest", "limit": 20000})
    b, _ = get_bytes(CDX + "?" + q)
    rows = json.loads(b or b"[]")
    return [dict(zip(rows[0], r)) for r in rows[1:]] if rows else []


def main(out_dir="data/raw/wayback", zips_only="1"):
    os.makedirs(out_dir, exist_ok=True)
    allrows = []
    for u in EXACT:
        try:
            allrows += cdx(u, "exact")
        except Exception as e:  # noqa: BLE001
            print("cdx fail", u, e)
        time.sleep(2)
    if zips_only == "1":
        PREFIXES.clear()
    for p in PREFIXES:
        try:
            allrows += cdx(p)
        except Exception as e:  # noqa: BLE001
            print("cdx fail", p, e)
        time.sleep(2)
    hyd = [r for r in allrows if re.search(r"hydrant", r["original"], re.I)]
    json.dump({"exact": EXACT, "prefixes": PREFIXES, "n_rows": len(allrows), "hydrant_rows": hyd},
              open(os.path.join(out_dir, "cdx_zips.json" if zips_only == "1" else "cdx.json"), "w"), indent=1)
    print("cdx rows", len(allrows), "hydrant rows", len(hyd))
    mp = os.path.join(out_dir, "MANIFEST.json")
    man = json.load(open(mp)) if os.path.exists(mp) else {}
    for r in hyd:
        if r.get("statuscode") not in ("200", "-"):
            continue
        name = r["original"].split("?")[0].rstrip("/").split("/")[-1] or "index.html"
        if not re.search(r"\.(zip|csv|xlsx?|dbf|kmz|json|html?)$", name, re.I) and "/2012/05/23/" not in r["original"]:
            continue
        if "/2012/05/23/" in r["original"]:
            name = "post.html"
        fn = f"{r['timestamp']}_{name}"
        url = f"https://web.archive.org/web/{r['timestamp']}id_/{r['original']}"
        try:
            b, _ = get_bytes(url)
        except Exception as e:  # noqa: BLE001
            man[fn] = {"url": url, "error": str(e)[:300]}; continue
        open(os.path.join(out_dir, fn), "wb").write(b)
        man[fn] = {"url": url, "original": r["original"], "timestamp": r["timestamp"],
                   "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}
        print("saved", fn, len(b))
        time.sleep(3)
    json.dump(man, open(os.path.join(out_dir, "MANIFEST.json"), "w"), indent=1, sort_keys=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
