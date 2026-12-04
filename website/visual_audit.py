"""Render every generated page at desktop and mobile sizes; collect visual QA artifacts."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright
import sys
root = Path(sys.argv[1]).resolve()
out = Path("visual-audit")
out.mkdir(exist_ok=True)
issues = []
pages = sorted(root.rglob("*.html"))
with sync_playwright() as p:
    browser = p.chromium.launch()
    for width,height in [(1440,900),(390,844)]:
        ctx = browser.new_context(viewport={"width":width,"height":height}, reduced_motion="reduce", device_scale_factor=1)
        for file in pages:
            name = file.relative_to(root).as_posix()
            page = ctx.new_page()
            page.on("pageerror", lambda error, n=name: issues.append({"page":n,"error":str(error)}))
            page.goto(file.as_uri(),wait_until="load")
            page.evaluate("document.fonts.ready")
            details = page.evaluate("""() => ({overflow:document.documentElement.scrollWidth>innerWidth+2,broken:[...document.images].filter(i=>i.complete&&!i.naturalWidth).map(i=>i.src)})""")
            if details["overflow"] or details["broken"]:
                issues.append({"page":name,"width":width,**details})
            page.screenshot(path=str(out/(str(width)+"-"+name.replace("/","-")+".png")),full_page=True,animations="disabled")
            page.close()
        ctx.close()
    browser.close()
(out/"report.json").write_text(json.dumps({"pages":len(pages),"viewports":2,"issues":issues},indent=2),encoding="utf-8")
print(json.dumps({"pages":len(pages),"viewports":2,"issues":issues},indent=2))
