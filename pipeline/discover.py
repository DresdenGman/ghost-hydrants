"""Discover public hydrant layers (and boundary layers) around Los Angeles County.

Searches ArcGIS Online's public catalog inside an LA County bounding box, then opens
each service, keeps layers whose name mentions hydrant, and records their schema.
Output: data/catalog/discovered_layers.json
"""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
from arcgis import get_json

BBOX = "-118.95,33.70,-117.65,34.82"  # LA County, WGS84
SEARCH = "https://www.arcgis.com/sharing/rest/search"
QUERIES = ["hydrant", "hydrants", "fire hydrant", "water network", "water distribution"]


def search(q):
    out, start = [], 1
    while start > 0 and start < 1000:
        j = get_json(SEARCH, {"q": f'{q} (type:"Feature Service" OR type:"Map Service")',
                              "bbox": BBOX, "num": 100, "start": start, "f": "json"})
        out += j.get("results", [])
        start = j.get("nextStart", -1)
        time.sleep(0.5)
    return out


def main(out_path):
    items = {}
    for q in QUERIES:
        try:
            for it in search(q):
                if it.get("access") == "public" and it.get("url"):
                    items[it["id"]] = it
        except Exception as e:  # noqa: BLE001
            print("search failed", q, e)
    print("candidate items:", len(items))
    def inspect(it):
        out = []
        svc = it["url"].rstrip("/")
        base = svc.rsplit("/", 1)[0] if svc.split("/")[-1].isdigit() else svc
        try:
            info = get_json(base, {"f": "json"}, retries=2, timeout=30)
        except Exception as e:  # noqa: BLE001
            return out
        for ly in info.get("layers", []) or []:
            name = (ly.get("name") or "")
            if "hydrant" not in name.lower():
                continue
            lurl = f"{base}/{ly['id']}"
            try:
                meta = get_json(lurl, {"f": "json"}, retries=2, timeout=30)
                cnt = get_json(lurl + "/query", {"where": "1=1", "returnCountOnly": "true", "f": "json"}, retries=2, timeout=60)
            except Exception as e:  # noqa: BLE001
                continue
            fields = [{"name": f["name"], "type": f["type"], "alias": f.get("alias")}
                      for f in meta.get("fields", []) or []]
            out.append({
                "item_id": it["id"], "item_title": it.get("title"), "owner": it.get("owner"),
                "org_id": it.get("orgId"), "item_modified_ms": it.get("modified"),
                "layer_url": lurl, "layer_name": name, "count": cnt.get("count"),
                "extent": meta.get("extent"), "edit_info": meta.get("editingInfo"),
                "date_fields": [f["name"] for f in fields if f["type"] == "esriFieldTypeDate"],
                "fields": fields})
        return out

    layers, seen_urls = [], set()
    with ThreadPoolExecutor(8) as ex:
        for res in ex.map(inspect, items.values()):
            for l in res:
                if l["layer_url"].lower() not in seen_urls:
                    seen_urls.add(l["layer_url"].lower()); layers.append(l)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w") as f:
        json.dump({"bbox": BBOX, "queries": QUERIES, "n_items": len(items),
                   "layers": sorted(layers, key=lambda d: d["layer_url"])}, f, indent=1)
    print("hydrant layers:", len(layers))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/catalog/discovered_layers.json")
