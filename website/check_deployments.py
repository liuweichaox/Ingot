"""Check output separation and navigation across independent domains."""
from pathlib import Path
import os

DIST = Path(__file__).resolve().parent / "dist"

def require(path, *strings):
    content = path.read_text(encoding="utf-8")
    for value in strings:
        if value not in content:
            raise AssertionError(f"{path}: missing {value}")

home, docs, pages = (DIST / x for x in ("home","docs","pages"))
assert not (home / "docs").exists()
assert not (docs / "docs").exists()
require(home/"index.html", '<html lang="en">', 'href="https://liuweichaox.github.io/Ingot/docs/"', 'assets/diagrams/architecture.en.svg', 'href="zh-CN/index.html"')
require(home/"zh-CN/index.html", '<html lang="zh-CN">', 'href="https://liuweichaox.github.io/Ingot/docs/zh-CN/"', 'assets/diagrams/architecture.zh-CN.svg')
require(home/"en/index.html", 'url=../index.html')
require(docs/"styles.css", ".docs article")
require(home/"styles.css", ".ingot-hero")
require(docs/"index.html", '<html lang="en">', 'href="https://liuweichaox.github.io/Ingot/"', 'href="architecture/index.html"')
require(docs/"zh-CN/index.html", '<html lang="zh-CN">', 'href="https://liuweichaox.github.io/Ingot/zh-CN/"')
require(docs/"en/index.html", 'url=../index.html')
require(docs/"architecture/index.html", '../assets/diagrams/architecture.en.svg')
require(docs/"zh-CN/architecture/index.html", '../../assets/diagrams/architecture.zh-CN.svg')
require(pages/"index.html", 'href="docs/index.html"')
require(pages/"docs/index.html", 'href="../index.html"')
require(pages/"zh-CN/index.html", 'href="../docs/zh-CN/index.html"')
for folder in (home,docs,pages):
    assert (folder / ".nojekyll").is_file()
    assert (folder / "styles.css").is_file()
print("Deployment isolation, cross-domain navigation and fallback paths passed.")

# Both language versions must have independent content and reciprocal navigation.
for base in (docs, pages / "docs"):
    for slug, title_zh, title_en in (
        ("engineering", "工程规范", "Engineering rules"),
        ("adr/root-monorepo", "根级模块化单仓库", "Root-level modular monorepo"),
    ):
        zh = base / "zh-CN" / slug / "index.html"
        en = base / slug / "index.html"
        require(zh, '<html lang="zh-CN">', title_zh, "科学优先 · AI 原生 · 证据驱动")
        require(en, '<html lang="en">', title_en, "Science First · AI Native · Evidence Driven")
        require(zh, 'href="' + os.path.relpath(en, zh.parent).replace(os.sep, "/") + '">English</a>')
        require(en, 'href="' + os.path.relpath(zh, en.parent).replace(os.sep, "/") + '">简体中文</a>')
        assert title_en not in zh.read_text(encoding="utf-8")
        assert title_zh not in en.read_text(encoding="utf-8")
