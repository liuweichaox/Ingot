"""Check output separation and navigation across independent domains."""
from pathlib import Path

DIST = Path(__file__).resolve().parent / "dist"

def require(path, *strings):
    content = path.read_text(encoding="utf-8")
    for value in strings:
        if value not in content:
            raise AssertionError(f"{path}: missing {value}")

home, docs, pages = (DIST / x for x in ("home","docs","pages"))
assert not (home / "docs").exists()
assert not (docs / "docs").exists()
require(home/"index.html", 'href="https://liuweichaox.github.io/Ingot/docs/"', 'href="https://liuweichaox.github.io/Ingot/"', 'assets/diagrams/architecture.en.svg')
require(home/"zh-CN/index.html", 'href="https://liuweichaox.github.io/Ingot/docs/zh-CN/"')
require(home/"en/index.html", 'url=../')
require(docs/"styles.css", "--accent:#365b4c")
require(home/"styles.css", "--void:#080b0c")
require(docs/"index.html", 'href="https://liuweichaox.github.io/Ingot/"', 'href="https://liuweichaox.github.io/Ingot/docs/"', 'href="architecture/index.html"')
require(docs/"zh-CN/index.html", 'href="https://liuweichaox.github.io/Ingot/zh-CN/"')
require(docs/"architecture/index.html", '../assets/diagrams/architecture.en.svg')
require(pages/"index.html", 'href="docs/index.html"')
require(pages/"docs/index.html", 'href="../index.html"')
for folder in (home,docs,pages):
    assert (folder / ".nojekyll").is_file()
    assert (folder / "styles.css").is_file()
print("Deployment isolation, cross-domain navigation and fallback paths passed.")
