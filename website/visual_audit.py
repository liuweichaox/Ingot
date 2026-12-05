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
    for width,height in [(1440,900),(1024,768),(390,844),(320,568),(844,390)]:
        ctx = browser.new_context(viewport={"width":width,"height":height}, reduced_motion="reduce", device_scale_factor=1)
        reference = None
        for file in pages:
            name = file.relative_to(root).as_posix()
            page = ctx.new_page()
            page.on("pageerror", lambda error, n=name: issues.append({"page":n,"error":str(error)}))
            page.goto(file.as_uri(),wait_until="load")
            page.evaluate("document.fonts.ready")
            details = page.evaluate("""() => ({overflow:document.documentElement.scrollWidth>innerWidth+2,broken:[...document.images].filter(i=>i.complete&&!i.naturalWidth).map(i=>i.src)})""")
            if details["overflow"] or details["broken"]:
                issues.append({"page":name,"width":width,**details})
            chapter_issues = page.evaluate("""() => [...document.querySelectorAll('.site-home main > section')].flatMap(s => {
                const c=s.querySelector('.chapter-content');
                if(!c)return ['missing chapter content'];
                const a=s.getBoundingClientRect(),b=c.getBoundingClientRect();
                return Math.abs(s.clientHeight-s.parentElement.clientHeight)>2 || b.top<a.top-2 || b.bottom>a.bottom+2 || b.left<a.left-2 || b.right>a.right+2 ? [s.className] : [];
            })""")
            if chapter_issues:
                issues.append({"page":name,"width":width,"chapter_fit":chapter_issues})
            geometry = page.evaluate("""() => {
                const article = document.querySelector('.docs > article');
                const sidebar = document.querySelector('.docs > .sidebar');
                if (!article || !sidebar) return null;
                const a = article.getBoundingClientRect(), s = sidebar.getBoundingClientRect();
                return [a.x, a.width, s.x, s.width];
            }""")
            if geometry is not None:
                if reference is None:
                    reference = geometry
                elif any(abs(a-b) > 1 for a,b in zip(geometry, reference)):
                    issues.append({"page":name,"width":width,"layout":geometry,"expected":reference})
            page.screenshot(path=str(out/(str(width)+"-"+name.replace("/","-")+".png")),full_page=True,animations="disabled")
            page.close()
        ctx.close()
    browser.close()
(out/"report.json").write_text(json.dumps({"pages":len(pages),"viewports":5,"issues":issues},indent=2),encoding="utf-8")
print(json.dumps({"pages":len(pages),"viewports":2,"issues":issues},indent=2))

if issues:
    raise SystemExit("Visual audit detected layout, overflow, image or script errors")
