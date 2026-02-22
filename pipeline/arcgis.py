"""Minimal ArcGIS REST client (stdlib only) used by the data workflow."""
import gzip, hashlib, json, time, urllib.parse, urllib.request

UA = "ghost-hydrants-research/1.0 (+reproducible open-data study)"


def get_json(url, params=None, retries=4, timeout=120):
    """GET for short queries; POST (form-encoded) when the query string is long,
    because servers reject long objectIds lists in a URL (HTTP 400/404)."""
    data = None
    if params:
        enc = urllib.parse.urlencode(params)
        if len(enc) > 1500:
            data = enc.encode()
        else:
            url = url + ("&" if "?" in url else "?") + enc
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": UA,
                **({"Content-Type": "application/x-www-form-urlencoded"} if data else {})})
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


def fetch_all_features(layer_url, out_sr=4326, chunk=500, where="1=1", max_offset=None, extra=None):
    """Fetch every feature by objectId chunks (works without pagination support).
    Returns (layer_meta, features). Dates stay as raw epoch milliseconds."""
    meta = get_json(layer_url, {"f": "json"})
    extra = extra or {}
    ids = get_json(layer_url + "/query", {"where": where, "returnIdsOnly": "true", "f": "json", **extra})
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


def resolve_layer(service_url, name_contains=""):
    """Return the URL of the first layer in a service whose name contains name_contains."""
    svc = get_json(service_url.rstrip("/"), {"f": "json"})
    for lyr in svc.get("layers", []):
        if name_contains.lower() in lyr.get("name", "").lower():
            return service_url.rstrip("/") + "/" + str(lyr["id"])
    raise RuntimeError(f"no layer matching {name_contains!r} in {service_url}")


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
