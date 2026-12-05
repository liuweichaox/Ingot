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
    suffix = "" if zh else ".en"
    prefix = "docs/" if zh else "docs/en/"
    for src, slug in [(f"docs/README{suffix}.md",""),(f"ARCHITECTURE{suffix}.md","architecture/"),(f"docs/roadmap{suffix}.md","roadmap/"),(("README.md" if zh else "README.en.md"),"overview/")]+[(f"{m}/README{suffix}.md",f"modules/{m}/") for m in MODULES]:
        PAGES[src] = prefix + slug + "index.html"
PAGES["examples/industrial/README.en.md"]="docs/en/examples/industrial/index.html"
PAGES["examples/industrial/README.md"]="docs/examples/industrial/index.html"
PAGES["docs/benchmark.en.md"]="docs/en/benchmark/index.html"
PAGES["docs/benchmark.md"]="docs/benchmark/index.html"
PAGES["docs/engineering.en.md"]="docs/en/engineering/index.html"
PAGES["docs/engineering.md"]="docs/engineering/index.html"
PAGES["docs/adr/0001-root-monorepo.en.md"]="docs/en/adr/root-monorepo/index.html"
PAGES["docs/adr/0001-root-monorepo.md"]="docs/adr/root-monorepo/index.html"

PAGES["docs/workbench.md"]="docs/workbench/index.html"
PAGES["docs/workbench.en.md"]="docs/en/workbench/index.html"

def is_docs(page):
    return page.startswith("docs/")

def physical(page):
    return page.removeprefix("docs/") if TARGET == "docs" else page

def public_path(page):
    return page.removesuffix("index.html")

def rel(page, target):
    asset = target.startswith("assets/") or target in ("styles.css", "scene.js")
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

PARTICLE_SCRIPT = ""
def shell(page,zh,title,content,docs=False,alternate=None):
    home = "index.html" if zh else "en/index.html"
    doc = "docs/index.html" if zh else "docs/en/index.html"
    alternate = alternate or ("docs/en/index.html" if zh and docs else "docs/index.html" if docs else "en/index.html" if zh else "index.html")
    nav = f'<a class="brand" href="{rel(page,home)}">{picture(page,"logo",zh,"")} Ingot</a><span class="spacer"></span>'+link(page,home,"官网" if zh else "Home")+link(page,doc,"文档" if zh else "Docs")+link(page,REPO,"GitHub")+link(page,alternate,"English" if zh else "简体中文")
    canonical = ""
    if TARGET != "combined":
        origin = DOCS_URL if docs else HOME_URL
        canonical = f'<link rel="canonical" href="{escape(origin+public_path(physical(page)),quote=True)}">'
    return f'''<!doctype html>
<html lang="{"zh-CN" if zh else "en"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="Ingot — evidence-driven industrial scientific discovery and problem solving"><title>{escape(title)} · Ingot</title>{canonical}<link rel="icon" href="{rel(page,"assets/branding/ingot-mark.svg")}" type="image/svg+xml"><link rel="stylesheet" href="{rel(page,"styles.css")}"></head>
<body class="site-{"docs" if docs else "home"}"><a class="skip" href="#content">{"跳至正文" if zh else "Skip to content"}</a><header><nav class="nav" aria-label="{"主导航" if zh else "Primary"}">{nav}</nav></header>{content}<footer><div class="wrap">Ingot · {"科学优先 · AI 原生 · 证据驱动" if zh else "Science First · AI Native · Evidence Driven"} · <a href="{REPO}">GitHub</a></div></footer><script defer src="{rel(page,"scene.js")}"></script></body></html>'''

def write(page,html):
    target=OUT/physical(page)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(html,encoding="utf-8")

def landing(zh):
    page = "index.html" if zh else "en/index.html"
    docs = "docs/" if zh else "docs/en/"
    eyebrow = "工业科学智能" if zh else "INDUSTRIAL SCIENTIFIC INTELLIGENCE"
    headline = "让未知，<em>变得可探索。</em>" if zh else "Make the unknown<br><em>explorable.</em>"
    lead = ("Ingot 是开源工业科学发现引擎，融合人工智能、科学计算、工业数据与领域知识，面向复杂工业科学问题，致力于规律发现、机理探索、科学建模、自主研发、实验设计与持续优化，推动可验证的工业科学发现。" if zh else "Ingot is an open-source industrial scientific discovery engine combining artificial intelligence, scientific computing, industrial data and domain knowledge. It aims to advance verifiable industrial scientific discovery through pattern discovery, mechanistic exploration, scientific modeling, autonomous R&D, experimental design and continuous optimization.")
    status = ("研究系统的开放架构 · 当前处于早期建设阶段" if zh else "OPEN RESEARCH ARCHITECTURE · EARLY DEVELOPMENT")
    cards = [
      ("01 / OBSERVE", "观察数据" if zh else "Observe", "让实验记录成为可检查、可追溯的科学数据。" if zh else "Make experimental records inspectable, structured and traceable."),
      ("02 / COMPUTE", "执行计算" if zh else "Compute", "用可复现的统计、模型与数值方法分析证据。" if zh else "Use reproducible statistics, models and numerical methods."),
      ("03 / DISCOVER", "探索假设" if zh else "Discover", "提出解释、比较证据，并主动寻找反例。" if zh else "Propose explanations, compare evidence and seek counterexamples.")
    ]
    tiles = "".join(f'<article class="capability"><span>{a}</span><h3>{b}</h3><p>{c}</p></article>' for a,b,c in cards)
    body = f"""
<main id="content">
<section class="ingot-hero">
  <div class="hero-copy">
    <p class="overline">{eyebrow}</p>
    <h1>{headline}</h1>
    <p class="hero-lead">{lead}</p>
    <div class="hero-actions">{link(page, docs+"index.html", "阅读研究文档 ↗" if zh else "READ THE DOCUMENTATION ↗", "action-primary")}{link(page, REPO, "探索开源仓库 ↗" if zh else "EXPLORE THE SOURCE ↗", "action-secondary")}</div>
    <p class="hero-status"><i></i>{status}</p>
  </div>
  <div class="specimen" aria-label="Scientific discovery visualization">
    
    <div class="specimen-graphic"><img class="hero-field" src="{rel(page, "assets/diagrams/discovery-surface.svg")}" alt="{"抽象数学等值线艺术示意" if zh else "Abstract mathematical contours"}"></div>
    <p class="art-credit">{"数学艺术 · 概念示意" if zh else "Mathematical art · conceptual illustration"}</p>
  </div>
  <div class="hero-index">I<br>N<br>G<br>O<br>T</div>
</section>
<section class="manifesto-band"><span>{"研究问题" if zh else "THE QUESTION"}</span><p>{"不只是让 AI 给出答案，而是让每一个答案都能回到数据、方法与证据。" if zh else "Not just asking AI for answers — making every answer accountable to data, methods and evidence."}</p></section>
<section class="capabilities-section">
  <div class="section-heading"><div><span class="section-no">01 — THE METHOD</span><h2>{"从观察到发现。" if zh else "From observation<br>to discovery."}</h2></div><p>{"科学发现是一条可以复核、可以反驳、可以持续推进的研究路径。" if zh else "Discovery is a research path that can be inspected, challenged and advanced."}</p></div>
  <div class="capability-grid">{tiles}</div>
</section>
<section class="workflow-section"><div class="section-heading"><div><span class="section-no">02 — THE RESEARCH LOOP</span><h2>{"把研究问题，<em>变成可执行的路径。</em>" if zh else "Turn a research question<br>into a path of inquiry."}</h2></div><p>{"Ingot 将研究过程组织为可观察、可执行、可检验、可追溯的步骤。" if zh else "Ingot organizes research into observable, executable, testable and traceable steps."}</p></div><div class="workflow-grid"><article><span>01 / FRAME</span><h3>{"定义问题" if zh else "Frame"}</h3><p>{"明确研究目标、边界、已有知识与待验证假设。" if zh else "Define the objective, constraints, existing knowledge and hypotheses to test."}</p></article><article><span>02 / CONNECT</span><h3>{"连接证据" if zh else "Connect"}</h3><p>{"组织数据、文献、领域知识与实验记录，保留来源和上下文。" if zh else "Bring together data, literature, domain knowledge and experimental records with their provenance."}</p></article><article><span>03 / EXECUTE</span><h3>{"执行方法" if zh else "Execute"}</h3><p>{"调用可复现的计算、分析工具与受控的智能工作流。" if zh else "Apply reproducible computation, analysis tools and controlled intelligent workflows."}</p></article><article><span>04 / EVALUATE</span><h3>{"评估结果" if zh else "Evaluate"}</h3><p>{"比较结果与证据，检查不确定性、反例和失败条件。" if zh else "Compare outcomes with evidence and inspect uncertainty, counterexamples and failure conditions."}</p></article><article><span>05 / PRESERVE</span><h3>{"沉淀知识" if zh else "Preserve"}</h3><p>{"记录方法、决策与结论，让后续研究能够复核和继续。" if zh else "Record methods, decisions and conclusions so future work can review and continue."}</p></article></div></section>
<section class="layers-section"><div class="section-heading"><div><span class="section-no">03 — THE BUILDING BLOCKS</span><h2>{"四种能力，<em>协同工作。</em>" if zh else "Four capabilities.<br>One coherent system."}</h2></div><p>{"数据、计算、知识和智能不是彼此孤立的产品，而是共同支撑研究发现的基础能力。" if zh else "Data, computation, knowledge and intelligence are not isolated products. They are foundational capabilities working together to support discovery."}</p></div><div class="layers-grid"><article><span>01</span><h3>Data</h3><p>{"结构化实验数据、元数据、来源记录与质量约束。" if zh else "Structured experimental data, metadata, provenance and quality constraints."}</p></article><article><span>02</span><h3>Compute</h3><p>{"可复现的分析、数值方法、模型执行与资源调度。" if zh else "Reproducible analysis, numerical methods, model execution and resource scheduling."}</p></article><article><span>03</span><h3>Knowledge</h3><p>{"领域概念、文献、关系、假设与可积累的研究上下文。" if zh else "Domain concepts, literature, relationships, hypotheses and cumulative research context."}</p></article><article><span>04</span><h3>Intelligence</h3><p>{"辅助推理、工具使用、规划与受控的自主工作流。" if zh else "Assisted reasoning, tool use, planning and controlled autonomous workflows."}</p></article></div></section>
<section class="architecture-section">
  <div class="section-heading"><div><span class="section-no">02 — THE SYSTEM</span><h2>{"为科学研究而组织。" if zh else "Organized around<br>scientific work."}</h2></div><p>{"八个通用子系统构成研究引擎。领域知识通过扩展接入，不把某个行业的业务模型写死在核心里。" if zh else "Eight general subsystems form the research engine. Domain expertise plugs in through extensions rather than hard-coding one industry's business model into the core."}</p></div>
  <div class="architecture-visual">{picture(page, "architecture", zh, "architecture-plate")}</div>
  <div class="architecture-link">{link(page, docs+"architecture/index.html", "查看系统架构 ↗" if zh else "EXPLORE THE ARCHITECTURE ↗", "text-link")}</div>
</section>
<section class="atlas-section" id="architecture-atlas"><div class="section-heading"><div><span class="section-no">{"技术设计" if zh else "TECHNICAL DESIGN"}</span><h2>{"系统架构" if zh else "System architecture"}</h2></div><p>{"八大核心科研子系统共同支撑工业科学发现，涵盖科学数据、科学计算、领域知识、智能推理、科学发现、研究策略与任务执行。各子系统已有初始实现，真实工业验证仍待完成。" if zh else "Eight core research subsystems support industrial scientific discovery through scientific data, computation, domain knowledge, intelligent reasoning, discovery, research strategy and execution. Initial implementations exist; real industrial validation remains pending."}</p></div><div class="atlas-index">{link(page,docs+"architecture/index.html","系统架构与科研流程 ↗" if zh else "Architecture and research lifecycle ↗")}{link(page,docs+"modules/compute/index.html","科学计算能力 ↗" if zh else "Scientific computing capabilities ↗")}{link(page,docs+"roadmap/index.html","研发路线 ↗" if zh else "Development roadmap ↗")}</div></section>
<section class="principle-section">
  <span class="section-no">03 — THE STANDARD</span>
  <div class="principle-quote">{"科学结论，必须经得起证据的追问。" if zh else "A scientific claim must survive the scrutiny of evidence."}</div>
  <div class="principle-meta"><span>{"可复现" if zh else "REPRODUCIBILITY"}</span><span>{"可追溯" if zh else "TRACEABILITY"}</span><span>{"可证伪" if zh else "FALSIFIABILITY"}</span><span>{"人工监督" if zh else "HUMAN OVERSIGHT"}</span></div>
</section>
<section class="roadmap-section">
  <div><span class="section-no">04 — WHAT'S NEXT</span><h2>{"从可信基础开始，逐步走向自主研究。" if zh else "Build the foundations.<br>Earn autonomy."}</h2></div>
  <div class="roadmap-copy"><p>{"当前优先建立统一科学对象、数据治理、可复现计算与证据追踪。自主研究和实验闭环将随着真实能力与验证逐步推进。" if zh else "The immediate priority is a sound scientific object model, data governance, reproducible computation and evidence traceability. Autonomous research and experimental loops will follow only as capabilities are implemented and validated."}</p>{link(page, docs+"roadmap/index.html", "阅读研发路线 ↗" if zh else "READ THE ROADMAP ↗", "text-link")}</div>
</section>
</main>"""
    write(page, shell(page, zh, "工业科学发现引擎" if zh else "Industrial Scientific Discovery Engine", body))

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
        if name.endswith(".zh-CN.md"):
            name = name.replace(".zh-CN.md", ".md")
        if name == "AGENTS.md":
            name = "docs/engineering.en.md" if page.startswith("docs/en/") else "docs/engineering.md"
        if name == "docs/adr/0001-root-monorepo.md":
            name = "docs/adr/0001-root-monorepo.en.md" if page.startswith("docs/en/") else "docs/adr/0001-root-monorepo.md"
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
    zh=not source.endswith(".en.md")
    prefix="docs/" if zh else "docs/en/"
    suffix="" if zh else ".en"
    sidebar=[]
    def item(src,label):
        target=PAGES[src]
        active=' aria-current="page"' if target==page else ""
        return f'<a href="{rel(page,target)}"{active}>{escape(label)}</a>'
    for src,label in [(f"docs/README{suffix}.md","文档首页" if zh else "Documentation"),(("README.md" if zh else "README.en.md"),"项目概览" if zh else "Overview"),(f"ARCHITECTURE{suffix}.md","系统架构" if zh else "Architecture"),(f"docs/roadmap{suffix}.md","研发路线" if zh else "Roadmap"),(f"docs/engineering{suffix}.md","工程规范" if zh else "Engineering rules"),(("docs/adr/0001-root-monorepo.md" if zh else "docs/adr/0001-root-monorepo.en.md"),"架构决策" if zh else "Architecture decision")]:
        sidebar.append(item(src,label))
    sidebar.append(item("examples/industrial/README.md" if zh else "examples/industrial/README.en.md","工业实验示例" if zh else "Industrial example"))
    sidebar.append(item(f"docs/workbench{suffix}.md","科研工作台" if zh else "Research workbench"))
    sidebar.append(item(f"docs/benchmark{suffix}.md","基准测试" if zh else "Benchmarks"))
    sidebar.append(f'<h3>{"模块" if zh else "Subsystems"}</h3>')
    for m in MODULES:
        sidebar.append(item(f"{m}/README{suffix}.md",LABELS.get(m,(m,m))[1 if zh else 0]))
    text=(ROOT/source).read_text(encoding="utf-8")
    # Remove redundant GitHub-specific jump navigation from the rendered overview only.
    if source in ("README.md","README.en.md"):
        text=re.sub(r'<div align="center">.*?</div>','',text,count=1,flags=re.S)
        text=re.sub(r'<details>.*?</details>','',text,flags=re.S)
        text=re.sub(r'<p align="right">.*?</p>','',text,flags=re.S)
        text=f"# {'项目概览' if zh else 'Project overview'}\n\n"+text
    md=markdown.Markdown(extensions=["fenced_code","tables","toc","sane_lists"],extension_configs={"toc":{"permalink":True}})
    html=rewrite(md.convert(text),source,page)
    counterpart=source[:-3]+".en.md" if zh else source.replace(".en.md",".md")
    if source in ("README.md","README.en.md"):
        counterpart = "README.en.md" if zh else "README.md"
    if source.startswith("docs/adr/0001-root-monorepo."):
        counterpart = "docs/adr/0001-root-monorepo.en.md" if zh else "docs/adr/0001-root-monorepo.md"
    if source in ("examples/industrial/README.md", "examples/industrial/README.en.md"):
        counterpart = "examples/industrial/README.en.md" if zh else "examples/industrial/README.md"
    alt=PAGES.get(counterpart,"docs/index.html" if not zh else "docs/en/index.html")
    atlas = ""
    if source in ("compute/README.md", "compute/README.en.md"):
        lang = "zh-CN" if zh else "en"
        src = rel(page, "assets/diagrams/atlas-compute-landscape." + lang + ".svg")
        title = "科学计算能力地图" if zh else "Scientific computing capabilities"
        atlas = f'<figure class="docs-atlas-figure"><a href="{src}"><img src="{src}" alt="{title}" loading="lazy"></a><figcaption>{title}</figcaption></figure>'
    search_label = "筛选文档目录" if zh else "Filter documentation"
    search = f'<label class="doc-filter-label" for="doc-filter">{search_label}</label><input id="doc-filter" type="search" placeholder="{search_label}" autocomplete="off"><p id="doc-filter-status" role="status"></p>'
    content=f'<main id="content" class="docs"><aside class="sidebar">{search}<nav aria-label="{"文档导航" if zh else "Documentation"}">{"".join(sidebar)}</nav></aside><article>{html}{atlas}</article></main>'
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
    if u.scheme != "https" or not u.hostname or u.username or u.password or u.query or u.fragment:
        raise argparse.ArgumentTypeError("Expected an HTTPS URL without credentials, query or fragment")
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
    shutil.copy2(ROOT/"website"/"scene.js", OUT/"scene.js")
    (OUT/".nojekyll").touch()
    if TARGET != "docs":
        for zh in (False,True): landing(zh)
    if TARGET != "home":
        for source,page in PAGES.items(): documentation(source,page)
    # Keep existing Chinese links working while making Chinese the canonical default.
    aliases = {}
    if TARGET != "docs":
        aliases["zh-CN/index.html"] = "index.html"
    if TARGET != "home":
        for source, page in PAGES.items():
            if not source.endswith(".en.md"):
                aliases["docs/zh-CN/" + page.removeprefix("docs/")] = page
    for alias, target in aliases.items():
        href = escape(rel(alias, target), quote=True)
        lang = "en" if target.startswith("docs/en/") else "zh-CN"
        label = "Continue to documentation" if lang == "en" else "前往中文页面"
        write(alias, f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta http-equiv="refresh" content="0; url={href}"><title>Ingot</title></head><body><a href="{href}">{label}</a></body></html>')
    validate()
    expected = {"home":2,"docs":len(PAGES),"combined":len(PAGES)+2}[TARGET] + len(aliases)
    actual = len(list(OUT.rglob("*.html")))
    if actual != expected:
        raise ValueError(f"Unexpected page count: {actual} != {expected}")
    print(f"Build target {TARGET}: {OUT.relative_to(ROOT)}")

if __name__=="__main__": main()
