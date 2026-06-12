"""Open every figures/anim/*.svg the way GitHub shows README images (as an <img>), in headless Chromium,
and take frames at several moments. Writes figures/anim/checks/<name>_t<sec>.png and a report that says
whether the picture changes over time (i.e. the animation runs) and whether it rendered at all."""
import glob, hashlib, json, os, pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
ANIM = ROOT / "figures" / "anim"
OUT = ANIM / "checks"
OUT.mkdir(exist_ok=True)
TIMES = [0.6, 2.5, 5.5]
report = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    for svg in sorted(ANIM.glob("*.svg")):
        page = b.new_page(viewport={"width": 1000, "height": 800})
        html = OUT / "_page.html"
        html.write_text(f'<html><body style="margin:0;background:#fff"><img id="i" src="{svg.as_uri()}"></body></html>')
        page.goto(html.as_uri())
        page.wait_for_function("document.getElementById('i').complete && document.getElementById('i').naturalWidth > 0")
        w = page.evaluate("document.getElementById('i').naturalWidth")
        hashes, last = [], 0.0
        for t in TIMES:
            page.wait_for_timeout(int((t - last) * 1000)); last = t
            f = OUT / f"{svg.stem}_t{t:.1f}.png"
            page.locator("#i").screenshot(path=str(f))
            hashes.append(hashlib.sha256(f.read_bytes()).hexdigest()[:12])
        report[svg.name] = {"rendered_width": w, "frame_hashes": hashes, "animates": len(set(hashes)) > 1,
                            "bytes": svg.stat().st_size}
        page.close()
    b.close()
(OUT / "_page.html").unlink(missing_ok=True)
(OUT / "report.json").write_text(json.dumps(report, indent=1))
print(json.dumps(report, indent=1))
bad = [k for k, v in report.items() if not v["animates"] or not v["rendered_width"]]
sys.exit(1 if bad else 0)
