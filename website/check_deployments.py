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
require(home/"index.html", '<html lang="zh-CN">', 'href="https://liuweichaox.github.io/Ingot/docs/"', 'assets/diagrams/architecture.zh-CN.svg', 'href="en/index.html"')
require(home/"en/index.html", '<html lang="en">', 'href="https://liuweichaox.github.io/Ingot/docs/en/"', 'assets/diagrams/architecture.en.svg')
require(home/"zh-CN/index.html", 'url=../index.html')
require(docs/"styles.css", ".docs article")
require(home/"styles.css", ".ingot-hero")
require(docs/"index.html", '<html lang="zh-CN">', 'href="https://liuweichaox.github.io/Ingot/"', 'href="architecture/index.html"')
require(docs/"en/index.html", '<html lang="en">', 'href="https://liuweichaox.github.io/Ingot/en/"')
require(docs/"zh-CN/index.html", 'url=../index.html')
require(docs/"architecture/index.html", '../assets/diagrams/architecture.zh-CN.svg')
require(docs/"en/architecture/index.html", '../../assets/diagrams/architecture.en.svg')
require(pages/"index.html", 'href="docs/index.html"')
require(pages/"docs/index.html", 'href="../index.html"')
require(pages/"en/index.html", 'href="../docs/en/index.html"')
for folder in (home,docs,pages):
    assert (folder / ".nojekyll").is_file()
    assert (folder / "styles.css").is_file()
print("Deployment isolation, cross-domain navigation and fallback paths passed.")
