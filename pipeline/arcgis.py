"""Minimal ArcGIS REST client (stdlib only) used by the data workflow."""
import gzip, hashlib, json, time, urllib.parse, urllib.request

UA = "ghost-hydrants-research/1.0 (+reproducible open-data study)"


def get_json(url, params=None, retries=4, timeout=120):
    if params:
        url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
            j = json.loads(body)
            if isinstance(j, dict) and "error" in j:
                raise RuntimeError(json.dumps(j["error"])[:300])
            return j
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"GET failed {url[:200]}: {last}")


def get_bytes(url, timeout=300):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(), dict(r.headers)


def fetch_all_features(layer_url, out_sr=4326, chunk=500, where="1=1", max_offset=None):
    """Fetch every feature by objectId chunks (works without pagination support).
    Returns (layer_meta, features). Dates stay as raw epoch milliseconds."""
    meta = get_json(layer_url, {"f": "json"})
    ids = get_json(layer_url + "/query", {"where": where, "returnIdsOnly": "true", "f": "json"})
    oid_field = ids.get("objectIdFieldName") or meta.get("objectIdField")
    oids = sorted(ids.get("objectIds") or [])
    feats = []
    for i in range(0, len(oids), chunk):
        part = oids[i:i + chunk]
        q = {"objectIds": ",".join(map(str, part)), "outFields": "*",
             "returnGeometry": "true", "outSR": out_sr, "f": "json"}
        if max_offset:
            q["maxAllowableOffset"] = max_offset
        j = get_json(layer_url + "/query", q)
        feats.extend(j.get("features", []))
        time.sleep(0.3)
    return meta, oid_field, oids, feats


def write_gz_json(path, obj):
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    with open(path, "wb") as f:
        with gzip.GzipFile(fileobj=f, mode="wb", mtime=0, filename="") as g:
            g.write(raw)
    return hashlib.sha256(raw).hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()
