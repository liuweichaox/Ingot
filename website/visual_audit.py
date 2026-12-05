"""Render every generated page at desktop and mobile sizes; collect visual QA artifacts."""
from pathlib import Path
import json
from playwright.sync_api import TimeoutError as PlaywrightTimeout, sync_playwright
import sys
root = Path(sys.argv[1]).resolve()
out = Path("visual-audit")
out.mkdir(exist_ok=True)
issues = []
pages = sorted(file for file in root.rglob("*.html")
               if 'http-equiv="refresh"' not in file.read_text(encoding="utf-8"))
with sync_playwright() as p:
    browser = p.chromium.launch()
    for width,height in [(1440,900),(1024,768),(390,844),(320,568),(844,390)]:
        touch = width <= 480
        ctx = browser.new_context(viewport={"width":width,"height":height}, reduced_motion="reduce",
                                  device_scale_factor=1, has_touch=touch)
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
            if page.locator("body.site-home").count():
                # Reach content through the browser's normal input paths.
                if touch:
                    session = ctx.new_cdp_session(page)
                    for kind, y in [("touchStart", .78), ("touchMove", .60), ("touchMove", .42), ("touchEnd", 0)]:
                        points = [{"x": width // 2, "y": int(height * y)}] if y else []
                        session.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": points})
                    session.detach()
                else:
                    page.mouse.move(width // 2, height // 2)
                    page.mouse.wheel(0, height // 2)
                try:
                    page.wait_for_function("window.scrollY > 0", timeout=1500)
                    page.keyboard.press("End")
                    page.wait_for_function(
                        "Math.ceil(window.scrollY + innerHeight) >= document.documentElement.scrollHeight - 2",
                        timeout=1500,
                    )
                except PlaywrightTimeout:
                    issues.append({"page": name, "width": width, "error": "Homepage scroll did not reach content"})
                finally:
                    page.evaluate("window.scrollTo(0, 0)")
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
print(json.dumps({"pages":len(pages),"viewports":5,"issues":issues},indent=2))

if issues:
    raise SystemExit("Visual audit detected layout, overflow, image or script errors")
