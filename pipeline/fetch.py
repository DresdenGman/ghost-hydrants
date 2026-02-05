"""Download every feature of selected layers, keep raw values, record provenance.

Usage: python pipeline/fetch.py data/catalog/registry.json data/raw
Each entry: {"slug": ..., "layer_url": ..., "role": "hydrants"|"boundary", "hub_item": optional}
Writes data/raw/<slug>/features.json.gz (Esri JSON features, outSR 4326, raw epoch-ms dates),
layer.json (service metadata) and appends to data/raw/MANIFEST.json.
"""
import datetime as dt, json, os, sys, urllib.parse
sys.path.insert(0, os.path.dirname(__file__))
from arcgis import fetch_all_features, write_gz_json, sha256_file, get_bytes, resolve_layer


def main(reg_path, out_dir, only=None):
    reg = json.load(open(reg_path))
    man_path = os.path.join(out_dir, "MANIFEST.json")
    manifest = json.load(open(man_path)) if os.path.exists(man_path) else {}
    for e in reg:
        if only and e["slug"] not in only:
            continue
        slug = e["slug"]
        d = os.path.join(out_dir, slug)
        os.makedirs(d, exist_ok=True)
        try:
            url = e.get("layer_url") or resolve_layer(e["service_url"], e.get("layer_match", ""))
            url = url.rstrip("/")
            print("fetch", slug, url, flush=True)
            meta, oid_field, oids, feats = fetch_all_features(url, chunk=e.get("chunk", 500), where=e.get("where", "1=1"),
                                                              max_offset=e.get("max_offset"), extra=e.get("extra"))
        except Exception as ex:  # noqa: BLE001
            print("  FAILED", ex); manifest[slug] = {"layer_url": e.get("layer_url") or e.get("service_url"), "error": str(ex)[:500]}; continue
        with open(os.path.join(d, "layer.json"), "w") as f:
            json.dump(meta, f, indent=1, sort_keys=True)
        raw_sha = write_gz_json(os.path.join(d, "features.json.gz"),
                                {"layer_url": url, "objectIdField": oid_field, "features": feats})
        rec = {"layer_url": url, "where": e.get("where", "1=1"), "extra": e.get("extra"), "item_title": e.get("item_title"), "publisher_account": e.get("publisher_account"), "max_offset": e.get("max_offset"), "role": e.get("role"), "agency": e.get("agency"),
               "fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
               "n_object_ids": len(oids), "n_features": len(feats),
               "layer_last_edit_ms": (meta.get("editingInfo") or {}).get("lastEditDate"),
               "data_last_edit_ms": (meta.get("editingInfo") or {}).get("dataLastEditDate"),
               "sha256_uncompressed_json": raw_sha,
               "sha256_gz": sha256_file(os.path.join(d, "features.json.gz"))}
        # Optional: the open-data portal's own CSV export, to see how the portal renders dates/nulls
        if e.get("hub_csv_url"):
            try:
                b, h = get_bytes(e["hub_csv_url"])
                p = os.path.join(d, "portal_export.csv")
                open(p, "wb").write(b)
                rec["portal_csv"] = {"url": e["hub_csv_url"], "bytes": len(b), "sha256": sha256_file(p)}
            except Exception as ex:  # noqa: BLE001
                rec["portal_csv"] = {"url": e["hub_csv_url"], "error": str(ex)[:300]}
        manifest[slug] = rec
        print("  ok", len(feats), "features", flush=True)
    with open(man_path, "w") as f:
        json.dump(manifest, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    only = set(sys.argv[3].split(",")) if len(sys.argv) > 3 and sys.argv[3] else None
    main(sys.argv[1], sys.argv[2], only)
