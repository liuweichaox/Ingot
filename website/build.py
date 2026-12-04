"""Build static, bilingual Ingot project and documentation sites."""
from pathlib import Path
from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import os
import argparse
import re
import shutil
import xml.etree.ElementTree as ET
import markdown

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "website" / "dist"
OUT = DIST / "pages"
TARGET = "combined"
HOME_URL = "https://liuweichaox.github.io/Ingot/"
DOCS_URL = "https://liuweichaox.github.io/Ingot/docs/"
REPO = "https://github.com/liuweichaox/Ingot"
MODULES = ("core","data","compute","knowledge","intelligence","discovery","scientist","runtime","domains","integrations","infrastructure","apps","tests","benchmarks","examples","deploy","scripts")
LABELS = {
 "core":("Core","科学内核"),"data":("Data","科学数据"),"compute":("Compute","科学计算"),
 "knowledge":("Knowledge","科学知识"),"intelligence":("Intelligence","人工智能"),
 "discovery":("Discovery","科学发现"),"scientist":("Scientist","自主科研"),
 "runtime":("Runtime","科研运行时")
}
PAGES = {}
for zh in (False, True):
    suffix = ".zh-CN" if zh else ""
    prefix = "docs/zh-CN/" if zh else "docs/"
    for src, slug in [(f"docs/README{suffix}.md",""),(f"ARCHITECTURE{suffix}.md","architecture/"),(f"docs/roadmap{suffix}.md","roadmap/"),(f"README{suffix}.md","overview/")]+[(f"{m}/README{suffix}.md",f"modules/{m}/") for m in MODULES]:
        PAGES[src] = prefix + slug + "index.html"
PAGES["AGENTS.md"]="docs/engineering/index.html"
PAGES["docs/adr/0001-root-monorepo.md"]="docs/adr/root-monorepo/index.html"

def is_docs(page):
    return page.startswith("docs/")

def physical(page):
    return page.removeprefix("docs/") if TARGET == "docs" else page

def public_path(page):
    return page.removesuffix("index.html")

def rel(page, target):
    asset = target.startswith("assets/") or target == "styles.css"
    if target == "styles.css" and TARGET == "combined" and is_docs(page):
        target = "docs/styles.css"
    if not asset and TARGET != "combined" and is_docs(page) != is_docs(target):
        if is_docs(target):
            return DOCS_URL + public_path(target.removeprefix("docs/"))
        return HOME_URL + public_path(target)
    local_target = target if asset else physical(target)
    return os.path.relpath(local_target, str(Path(physical(page)).parent)).replace(os.sep,"/")

def picture(page, kind, zh=False, cls="diagram"):
    if kind == "logo":
        light, dark = "assets/branding/ingot-mark.svg", "assets/branding/ingot-mark-dark.svg"
        alt = "Ingot"
    else:
        stem = f"assets/diagrams/{kind}.{'zh-CN' if zh else 'en'}"
        light, dark = stem+".svg", stem+".dark.svg"
        alt = ("Ingot 科研图示" if zh else "Ingot scientific diagram")
    return f'<picture class="{cls}"><source media="(prefers-color-scheme: dark)" srcset="{rel(page,dark)}"><img src="{rel(page,light)}" alt="{alt}"></picture>'

def link(page,target,label,cls=""):
    href = target if target.startswith("https://") else rel(page,target)
    return f'<a class="{cls}" href="{escape(href,quote=True)}">{escape(label)}</a>'

def shell(page,zh,title,content,docs=False,alternate=None):
    home = "zh-CN/index.html" if zh else "index.html"
    doc = "docs/zh-CN/index.html" if zh else "docs/index.html"
    alternate = alternate or ("docs/index.html" if zh and docs else "docs/zh-CN/index.html" if docs else "index.html" if zh else "zh-CN/index.html")
    nav = f'<a class="brand" href="{rel(page,home)}">{picture(page,"logo",zh,"")} Ingot</a><span class="spacer"></span>'+link(page,home,"官网" if zh else "Home")+link(page,doc,"文档" if zh else "Docs")+link(page,REPO,"GitHub")+link(page,alternate,"English" if zh else "简体中文")
    canonical = ""
    if TARGET != "combined":
        origin = DOCS_URL if docs else HOME_URL
        canonical = f'<link rel="canonical" href="{escape(origin+public_path(physical(page)),quote=True)}">'
    return f'''<!doctype html>
<html lang="{"zh-CN" if zh else "en"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="Ingot — evidence-driven scientific discovery and problem solving"><title>{escape(title)} · Ingot</title>{canonical}<link rel="icon" href="{rel(page,"assets/branding/ingot-mark.svg")}" type="image/svg+xml"><link rel="stylesheet" href="{rel(page,"styles.css")}"></head>
<body class="site-{"docs" if docs else "home"}"><a class="skip" href="#content">{"跳至正文" if zh else "Skip to content"}</a><header><nav class="nav" aria-label="Primary">{nav}</nav></header>{content}<footer><div class="wrap">Ingot · Science First · AI Native · Evidence Driven · <a href="{REPO}">GitHub</a></div></footer></body></html>'''

def write(page,html):
    target=OUT/physical(page)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(html,encoding="utf-8")

def landing(zh):
    page="zh-CN/index.html" if zh else "index.html"
    docs="docs/zh-CN/" if zh else "docs/"
    hero=("从实验数据，到科学发现与问题解决。" if zh else "From experimental data to scientific discovery and solutions.")
    subtitle=("面向复杂科研问题的 AI for Science 引擎。科学计算、实验数据、领域知识和自主研究在同一证据体系中协作。" if zh else "An AI for Science engine for complex research problems. Scientific computing, experimental data, domain knowledge and autonomous research work within one evidence-driven system.")
    caps=[("Scientific computing","科学计算","Mathematics, statistics, models and optimization.","数学、统计、模型与优化。"),("Scientific discovery","科学发现","Competing hypotheses, falsification and validation.","竞争性假设、证伪与验证。"),("Autonomous research","自主科研","Research decisions and verified experimental feedback.","研究决策与经核实的实验反馈。")]
    cards="".join(f'<div class="tile"><h3>{b if zh else a}</h3><p>{d if zh else c}</p></div>' for a,b,c,d in caps)
    body=f'<main id="content" class="wrap"><div class="hero"><div><div class="eyebrow">AI for Science / Scientific Discovery Engine</div><h1>{hero}</h1><p class="lead">{subtitle}</p><div class="buttons">{link(page,docs+"index.html","阅读文档" if zh else "Explore documentation","btn primary")}{link(page,REPO,"GitHub","btn")}</div></div><div class="hero-art"><img class="field-art" src="{rel(page,"assets/diagrams/scientific-field.svg")}" alt="Scientific data field visualization"><div class="field-caption"><strong>INGOT / SCIENTIFIC DISCOVERY</strong><span>DATA → COMPUTE → EVIDENCE → DISCOVERY</span></div></div></div><div class="status">{"当前为架构基线：科研能力尚待实现和独立验证。" if zh else "Architecture baseline: research capabilities await implementation and independent validation."}</div><section><h2>{"科研核心能力" if zh else "Research capabilities"}</h2><div class="cards">{cards}</div></section><section><h2>{"八大核心子系统" if zh else "Eight core subsystems"}</h2>{picture(page,"architecture",zh)}{link(page,docs+"architecture/index.html","完整架构" if zh else "Full architecture")}</section><section><h2>{"证据驱动科研闭环" if zh else "Evidence-driven research lifecycle"}</h2>{picture(page,"workflow",zh)}</section><section><h2>{"研发路线" if zh else "Development roadmap"}</h2><p>{"从可信数据与基线计算逐步走向自主科研和工业验证。" if zh else "From trusted data and baseline computation toward autonomous research and industrial validation."}</p>{link(page,docs+"roadmap/index.html","查看路线图" if zh else "Read the roadmap","btn")}</section></main>'
    write(page,shell(page,zh,"科学发现引擎" if zh else "Scientific Discovery Engine",body))

def rewrite(html,source,page):
    # Canonical Markdown is trusted repository content; rewrite relative asset and page links.
    def attr(m):
        key,value=m.group(1),m.group(2)
        u=urlsplit(value)
        if u.scheme or value.startswith(("#","//")) or not u.path:
            return m.group(0)
        target=(ROOT/Path(source).parent/unquote(u.path)).resolve()
        try:
            name=target.relative_to(ROOT).as_posix()
        except ValueError:
            raise ValueError(f"Link escapes repository: {source}: {value}")
        if name in PAGES:
            result=rel(page,PAGES[name])
        elif name.startswith("assets/") and target.is_file():
            result=rel(page,name)
        elif target.exists():
            result=REPO+"/blob/main/"+name
        else:
            raise ValueError(f"Missing source link: {source}: {value}")
        if u.query: result+="?"+u.query
        if u.fragment: result+="#"+u.fragment
        return f'{key}="{escape(result,quote=True)}"'
    return re.sub(r'\b(href|src|srcset)="([^"]+)"',attr,html)

def documentation(source,page):
    zh="zh-CN" in source
    prefix="docs/zh-CN/" if zh else "docs/"
    suffix=".zh-CN" if zh else ""
    sidebar=[]
    def item(src,label):
        target=PAGES[src]
        active=' aria-current="page"' if target==page else ""
        return f'<a href="{rel(page,target)}"{active}>{escape(label)}</a>'
    for src,label in [(f"docs/README{suffix}.md","文档首页" if zh else "Documentation"),(f"README{suffix}.md","项目概览" if zh else "Overview"),(f"ARCHITECTURE{suffix}.md","系统架构" if zh else "Architecture"),(f"docs/roadmap{suffix}.md","研发路线" if zh else "Roadmap"),("AGENTS.md","工程规范" if zh else "Engineering rules"),("docs/adr/0001-root-monorepo.md","架构决策" if zh else "Architecture decision")]:
        sidebar.append(item(src,label))
    sidebar.append(f'<h3>{"模块" if zh else "Subsystems"}</h3>')
    for m in MODULES:
        sidebar.append(item(f"{m}/README{suffix}.md",LABELS.get(m,(m,m))[1 if zh else 0]))
    text=(ROOT/source).read_text(encoding="utf-8")
    # Remove redundant GitHub-specific jump navigation from the rendered overview only.
    if source in ("README.md","README.zh-CN.md"):
        text=re.sub(r'<div align="center">.*?</div>','',text,count=1,flags=re.S)
        text=re.sub(r'<details>.*?</details>','',text,flags=re.S)
        text=re.sub(r'<p align="right">.*?</p>','',text,flags=re.S)
        text=f"# {'项目概览' if zh else 'Project overview'}\n\n"+text
    md=markdown.Markdown(extensions=["fenced_code","tables","toc","sane_lists"],extension_configs={"toc":{"permalink":True}})
    html=rewrite(md.convert(text),source,page)
    counterpart=source.replace(".zh-CN.md",".md") if zh else source[:-3]+".zh-CN.md"
    alt=PAGES.get(counterpart,"docs/zh-CN/index.html" if not zh else "docs/index.html")
    content=f'<main id="content" class="docs"><aside class="sidebar"><nav aria-label="Documentation">{"".join(sidebar)}</nav></aside><article>{html}</article></main>'
    write(page,shell(page,zh,source.split("/")[-1].replace(".md",""),content,True,alt))

class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.urls=[]
    def handle_starttag(self,tag,attrs):
        self.urls.extend(v for k,v in attrs if k in ("href","src","srcset") and v)

def validate():
    for svg in OUT.rglob("*.svg"):
        ET.parse(svg)
    for page in OUT.rglob("*.html"):
        parser=Links();parser.feed(page.read_text(encoding="utf-8"))
        for value in parser.urls:
            u=urlsplit(value)
            if u.scheme or value.startswith(("#","//")) or not u.path: continue
            dest=(page.parent/unquote(u.path)).resolve()
            if not dest.is_relative_to(OUT) or not dest.exists():
                raise ValueError(f"Broken local link: {page.relative_to(OUT)}: {value}")
    print(f"Validated {len(list(OUT.rglob('*.html')))} HTML pages and {len(list(OUT.rglob('*.svg')))} SVG files.")

def origin(value):
    u = urlsplit(value)
    if u.scheme != "https" or not u.hostname or u.username or u.password or u.query or u.fragment or u.path not in ("", "/"):
        raise argparse.ArgumentTypeError("Expected an HTTPS origin without path, credentials or query")
    return value.rstrip("/") + "/"

def main():
    global OUT, TARGET, HOME_URL, DOCS_URL
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=("combined","home","docs"), default="combined")
    parser.add_argument("--home-url", type=origin, default=HOME_URL)
    parser.add_argument("--docs-url", type=origin, default=DOCS_URL)
    args = parser.parse_args()
    TARGET, HOME_URL, DOCS_URL = args.target, args.home_url, args.docs_url
    OUT = DIST / {"combined":"pages","home":"home","docs":"docs"}[TARGET]
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    shutil.copytree(ROOT/"assets",OUT/"assets")
    if TARGET in ("combined", "home"):
        shutil.copy2(ROOT/"website"/"styles-home.css", OUT/"styles.css")
    if TARGET in ("combined", "docs"):
        docs_css = OUT / "docs" / "styles.css" if TARGET == "combined" else OUT / "styles.css"
        docs_css.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT/"website"/"styles-docs.css", docs_css)
    (OUT/".nojekyll").touch()
    if TARGET != "docs":
        for zh in (False,True): landing(zh)
    if TARGET != "home":
        for source,page in PAGES.items(): documentation(source,page)
    if TARGET == "home":
        # Preserve the previous site's English entry point without keeping stale generated pages.
        alias = OUT / "en" / "index.html"
        alias.parent.mkdir(parents=True, exist_ok=True)
        alias.write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=../"><link rel="canonical" href="'+escape(HOME_URL,quote=True)+'"><title>Ingot</title></head><body><a href="../">Ingot home</a></body></html>',encoding="utf-8")
    validate()
    expected = {"home":3,"docs":len(PAGES),"combined":len(PAGES)+2}[TARGET]
    actual = len(list(OUT.rglob("*.html")))
    if actual != expected:
        raise ValueError(f"Unexpected page count: {actual} != {expected}")
    print(f"Build target {TARGET}: {OUT.relative_to(ROOT)}")

if __name__=="__main__": main()
