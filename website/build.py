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

def atlas_picture(page, name, zh=True):
    labels = {
      'research-loop': ('自主科研闭环', 'Autonomous Research Loop'),
      'capability-map': ('AI Scientist 能力图谱', 'AI Scientist Capability Map'),
      'evidence-graph': ('科学证据关系图', 'Scientific Evidence Graph'),
      'compute-landscape': ('科学计算能力地图', 'Scientific Computing Landscape'),
      'domain-ecosystem': ('跨学科领域扩展', 'Cross-domain Ecosystem'),
      'scientific-objects': ('统一科学对象模型', 'Scientific Object Model'),
      'trust-boundaries': ('可信性与安全边界', 'Trust and Safety Boundaries'),
      'dependency-map': ('子系统依赖关系', 'Subsystem Dependency Map'),
      'plugin-lifecycle': ('插件生命周期', 'Plugin Lifecycle'),
      'data-lineage': ('数据血缘与溯源', 'Data Lineage'),
      'runtime-lifecycle': ('运行时执行生命周期', 'Runtime Lifecycle'),
      'deployment-topology': ('部署拓扑', 'Deployment Topology'),
      'experiment-design': ('实验设计与决策', 'Experiment Design'),
      'evaluation-framework': ('科学评估框架', 'Scientific Evaluation'),
      'observability-model': ('可观测性与审计', 'Observability'),
      'integration-boundary': ('集成与适配边界', 'Integration Boundary'),
      'governance-model': ('治理与人工监督', 'Governance'),
      'system-context': ('系统上下文与参与者', 'System Context & Actors'),
      'scientific-state-machine': ('科学研究状态机', 'Scientific Research State Machine'),
      'research-sequence': ('科研执行时序图', 'Research Execution Sequence'),
      'scientific-data-model': ('科学数据实体关系图', 'Scientific Data Model'),
      'dependency-map': ('子系统依赖关系', 'Subsystem Dependency Map'),
      'plugin-lifecycle': ('插件生命周期', 'Plugin Lifecycle'),
      'data-lineage': ('数据血缘与溯源', 'Data Lineage and Provenance'),
      'runtime-lifecycle': ('运行时执行生命周期', 'Runtime Execution Lifecycle'),
      'deployment-topology': ('部署拓扑', 'Deployment Topology'),
      'experiment-design': ('实验设计与决策', 'Experiment Design and Decision'),
      'evaluation-framework': ('科学评估框架', 'Scientific Evaluation Framework'),
      'observability-model': ('可观测性与审计模型', 'Observability and Audit Model'),
      'integration-boundary': ('集成与适配边界', 'Integration and Adapter Boundary'),
      'governance-model': ('治理与人工监督', 'Governance and Human Oversight')
    }
    alt = labels[name][0 if zh else 1]
    src = rel(page, 'assets/diagrams/atlas-' + name + '.svg')
    return f'<img class="atlas-art" src="{src}" alt="{escape(alt)}" loading="lazy" decoding="async">'

def link(page,target,label,cls=""):
    href = target if target.startswith("https://") else rel(page,target)
    return f'<a class="{cls}" href="{escape(href,quote=True)}">{escape(label)}</a>'

PARTICLE_SCRIPT = ""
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
<body class="site-{"docs" if docs else "home"}"><a class="skip" href="#content">{"跳至正文" if zh else "Skip to content"}</a><header><nav class="nav" aria-label="Primary">{nav}</nav></header>{content}<footer><div class="wrap">Ingot · Science First · AI Native · Evidence Driven · <a href="{REPO}">GitHub</a></div></footer><script defer src="{rel(page,"scene.js")}"></script></body></html>'''

def write(page,html):
    target=OUT/physical(page)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(html,encoding="utf-8")

def landing(zh):
    page = "zh-CN/index.html" if zh else "index.html"
    docs = "docs/zh-CN/" if zh else "docs/"
    eyebrow = "开放科学智能 / OPEN SCIENTIFIC INTELLIGENCE" if zh else "OPEN SCIENTIFIC INTELLIGENCE"
    headline = "让未知，<em>变得可探索。</em>" if zh else "Make the unknown<br><em>explorable.</em>"
    lead = ("Ingot 是一个面向科学发现的开源系统。它把实验数据、科学计算、领域知识与 AI 研究流程连接起来，让问题能够被拆解、假设能够被检验、结论能够追溯。" if zh else "Ingot is an open system for scientific discovery. It connects experimental data, scientific computation, domain knowledge and AI research workflows — so questions can be decomposed, hypotheses tested and conclusions traced.")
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
    <div class="specimen-top"><span>FIELD STUDY / 0001</span><span>FIG. A</span></div>
    <div class="specimen-graphic">{picture(page, "architecture", zh, "specimen-diagram")}</div>
    <div class="specimen-bottom"><span>DATA → MODEL → EVIDENCE</span><span>INGOT / SCIENCE ENGINE</span></div>
  </div>
  <div class="hero-index">I<br>N<br>G<br>O<br>T</div>
</section>
<section class="manifesto-band"><span>THE QUESTION</span><p>{"不只是让 AI 给出答案，而是让每一个答案都能回到数据、方法与证据。" if zh else "Not just asking AI for answers — making every answer accountable to data, methods and evidence."}</p></section>
<section class="capabilities-section">
  <div class="section-heading"><div><span class="section-no">01 — THE METHOD</span><h2>{"从观察到发现。" if zh else "From observation<br>to discovery."}</h2></div><p>{"科学发现不是一次模型调用，而是一条可以复核、可以反驳、可以持续推进的研究路径。" if zh else "Discovery is not a single model call. It is a research path that can be inspected, challenged and advanced."}</p></div>
  <div class="capability-grid">{tiles}</div>
</section>
<section class="workflow-section"><div class="section-heading"><div><span class="section-no">02 — THE RESEARCH LOOP</span><h2>{"把研究问题，<em>变成可执行的路径。</em>" if zh else "Turn a research question<br>into a path of inquiry."}</h2></div><p>{"Ingot 的目标不是让模型直接跳到答案，而是把研究过程拆成可观察、可执行、可检验、可追溯的步骤。" if zh else "Ingot is designed to make the research process observable, executable, testable and traceable — rather than letting a model jump straight to an answer."}</p></div><div class="workflow-grid"><article><span>01 / FRAME</span><h3>{"定义问题" if zh else "Frame"}</h3><p>{"明确研究目标、边界、已有知识与待验证假设。" if zh else "Define the objective, constraints, existing knowledge and hypotheses to test."}</p></article><article><span>02 / CONNECT</span><h3>{"连接证据" if zh else "Connect"}</h3><p>{"组织数据、文献、领域知识与实验记录，保留来源和上下文。" if zh else "Bring together data, literature, domain knowledge and experimental records with their provenance."}</p></article><article><span>03 / EXECUTE</span><h3>{"执行方法" if zh else "Execute"}</h3><p>{"调用可复现的计算、分析工具与受控的智能工作流。" if zh else "Apply reproducible computation, analysis tools and controlled intelligent workflows."}</p></article><article><span>04 / EVALUATE</span><h3>{"评估结果" if zh else "Evaluate"}</h3><p>{"比较结果与证据，检查不确定性、反例和失败条件。" if zh else "Compare outcomes with evidence and inspect uncertainty, counterexamples and failure conditions."}</p></article><article><span>05 / PRESERVE</span><h3>{"沉淀知识" if zh else "Preserve"}</h3><p>{"记录方法、决策与结论，让后续研究能够复核和继续。" if zh else "Record methods, decisions and conclusions so future work can review and continue."}</p></article></div></section>
<section class="layers-section"><div class="section-heading"><div><span class="section-no">03 — THE BUILDING BLOCKS</span><h2>{"四种能力，<em>协同工作。</em>" if zh else "Four capabilities.<br>One coherent system."}</h2></div><p>{"数据、计算、知识和智能不是彼此孤立的产品，而是共同支撑研究发现的基础能力。" if zh else "Data, computation, knowledge and intelligence are not isolated products. They are foundational capabilities working together to support discovery."}</p></div><div class="layers-grid"><article><span>01</span><h3>Data</h3><p>{"结构化实验数据、元数据、来源记录与质量约束。" if zh else "Structured experimental data, metadata, provenance and quality constraints."}</p></article><article><span>02</span><h3>Compute</h3><p>{"可复现的分析、数值方法、模型执行与资源调度。" if zh else "Reproducible analysis, numerical methods, model execution and resource scheduling."}</p></article><article><span>03</span><h3>Knowledge</h3><p>{"领域概念、文献、关系、假设与可积累的研究上下文。" if zh else "Domain concepts, literature, relationships, hypotheses and cumulative research context."}</p></article><article><span>04</span><h3>Intelligence</h3><p>{"辅助推理、工具使用、规划与受控的自主工作流。" if zh else "Assisted reasoning, tool use, planning and controlled autonomous workflows."}</p></article></div></section>
<section class="architecture-section">
  <div class="section-heading"><div><span class="section-no">02 — THE SYSTEM</span><h2>{"为科学研究而组织。" if zh else "Organized around<br>scientific work."}</h2></div><p>{"八个通用子系统构成研究引擎。领域知识通过扩展接入，不把某个行业的业务模型写死在核心里。" if zh else "Eight general subsystems form the research engine. Domain expertise plugs in through extensions rather than hard-coding one industry's business model into the core."}</p></div>
  <div class="architecture-visual">{picture(page, "architecture", zh, "architecture-plate")}</div>
  <div class="architecture-link">{link(page, docs+"architecture/index.html", "查看系统架构 ↗" if zh else "EXPLORE THE ARCHITECTURE ↗", "text-link")}</div>
</section>
<section class="atlas-section" id="architecture-atlas"><div class="section-heading"><div><span class="section-no">04 — THE ARCHITECTURE ATLAS</span><h2>{"不止一张架构图。<em>一整套科学系统图谱。</em>" if zh else "More than a diagram.<br><em>A complete scientific atlas.</em>"}</h2></div><p>{"从科学研究过程、模块边界到数据血缘、运行部署、评估治理。17 张互补图示，覆盖系统设计、运行和验证。" if zh else "From scientific inquiry and module boundaries to data lineage, deployment, evaluation and governance. Seventeen complementary views cover design, operation and validation."}</p></div><div class="atlas-index"><a href="#atlas-group-0"><span>01</span><strong>{"研究与发现" if zh else "Research & discovery"}</strong></a><a href="#atlas-group-1"><span>02</span><strong>{"科学能力与对象" if zh else "Scientific foundations"}</strong></a><a href="#atlas-group-2"><span>03</span><strong>{"工程与执行" if zh else "Engineering & execution"}</strong></a><a href="#atlas-group-3"><span>04</span><strong>{"可信与治理" if zh else "Trust & governance"}</strong></a></div></section>
<section class="atlas-chapter" id="atlas-group-0"><h2>{"研究与发现" if zh else "Research & discovery"}</h2><div class="atlas-strip"><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 01</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-research-loop.svg')}">{atlas_picture(page, "research-loop", zh)}</a><figcaption><strong>{"自主科研闭环" if zh else "Autonomous Research Loop"}</strong><span>{"研究状态、反馈和可证伪路径" if zh else "Research state, feedback and falsifiable paths"}</span></figcaption></figure><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 02</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-capability-map.svg')}">{atlas_picture(page, "capability-map", zh)}</a><figcaption><strong>{"AI Scientist 能力图谱" if zh else "AI Scientist Capability Map"}</strong><span>{"智能技术与科研职责的边界" if zh else "Boundaries between AI and scientific roles"}</span></figcaption></figure><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 03</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-evidence-graph.svg')}">{atlas_picture(page, "evidence-graph", zh)}</a><figcaption><strong>{"科学证据关系图" if zh else "Scientific Evidence Graph"}</strong><span>{"从问题到发现的完整证据链" if zh else "Evidence lineage from question to finding"}</span></figcaption></figure><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 13</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-experiment-design.svg')}">{atlas_picture(page, "experiment-design", zh)}</a><figcaption><strong>{"实验设计与决策" if zh else "Experiment Design & Decision"}</strong><span>{"竞争性假设、区分性实验与核实反馈" if zh else "Competing hypotheses, discriminating experiments and verified feedback"}</span></figcaption></figure><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 14</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-evaluation-framework.svg')}">{atlas_picture(page, "evaluation-framework", zh)}</a><figcaption><strong>{"科学评估框架" if zh else "Scientific Evaluation Framework"}</strong><span>{"有效性、校准、复现性与基线比较" if zh else "Validity, calibration, reproducibility and baseline comparison"}</span></figcaption></figure><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 18</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-system-context.svg')}">{atlas_picture(page, "system-context", zh)}</a><figcaption><strong>{"系统上下文与参与者" if zh else "System Context & Actors"}</strong><span>{"展示研究者、Ingot 与外部数据、模型、计算及实验系统的交互边界。" if zh else "Researcher, Ingot and its external data, model, compute and laboratory actors."}</span></figcaption></figure><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 19</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-scientific-state-machine.svg')}">{atlas_picture(page, "scientific-state-machine", zh)}</a><figcaption><strong>{"科学研究状态机" if zh else "Scientific Research State Machine"}</strong><span>{"研究状态、阶段转换、复核回退与结束条件。" if zh else "Research states, transitions, review loops and terminal conditions."}</span></figcaption></figure><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 20</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-research-sequence.svg')}">{atlas_picture(page, "research-sequence", zh)}</a><figcaption><strong>{"科研执行时序图" if zh else "Research Execution Sequence"}</strong><span>{"研究编排器与数据、计算、发现、人工复核之间的调用顺序。" if zh else "Call sequence between orchestration, data, compute, discovery and human review."}</span></figcaption></figure><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 21</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-scientific-data-model.svg')}">{atlas_picture(page, "scientific-data-model", zh)}</a><figcaption><strong>{"科学数据实体关系图" if zh else "Scientific Data Model"}</strong><span>{"研究、问题、数据集、观察、假设、证据与发现之间的关系。" if zh else "Relationships among research, questions, datasets, observations, hypotheses, evidence and findings."}</span></figcaption></figure></div><p class="atlas-hint">{"横向浏览 · 点击图形查看原始 SVG" if zh else "Browse horizontally · open a figure to inspect its SVG"}</p></section>
<section class="atlas-chapter" id="atlas-group-1"><h2>{"科学能力与对象" if zh else "Scientific foundations"}</h2><div class="atlas-strip"><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 04</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-compute-landscape.svg')}">{atlas_picture(page, "compute-landscape", zh)}</a><figcaption><strong>{"科学计算能力地图" if zh else "Scientific Computing Landscape"}</strong><span>{"可组合、可替换的计算方法" if zh else "Composable and replaceable methods"}</span></figcaption></figure><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 05</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-domain-ecosystem.svg')}">{atlas_picture(page, "domain-ecosystem", zh)}</a><figcaption><strong>{"跨学科领域扩展" if zh else "Cross-domain Ecosystem"}</strong><span>{"通用内核与领域专业知识解耦" if zh else "Domain expertise separated from the core"}</span></figcaption></figure><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 06</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-scientific-objects.svg')}">{atlas_picture(page, "scientific-objects", zh)}</a><figcaption><strong>{"统一科学对象模型" if zh else "Scientific Object Model"}</strong><span>{"跨模块共享的科学语义" if zh else "Shared scientific semantics across subsystems"}</span></figcaption></figure><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 08</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-dependency-map.svg')}">{atlas_picture(page, "dependency-map", zh)}</a><figcaption><strong>{"子系统依赖关系" if zh else "Subsystem Dependency Map"}</strong><span>{"核心契约与子系统的允许依赖方向" if zh else "Allowed dependency directions around core contracts"}</span></figcaption></figure></div><p class="atlas-hint">{"横向浏览 · 点击图形查看原始 SVG" if zh else "Browse horizontally · open a figure to inspect its SVG"}</p></section>
<section class="atlas-chapter" id="atlas-group-2"><h2>{"工程与执行" if zh else "Engineering & execution"}</h2><div class="atlas-strip"><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 09</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-plugin-lifecycle.svg')}">{atlas_picture(page, "plugin-lifecycle", zh)}</a><figcaption><strong>{"插件生命周期" if zh else "Plugin Lifecycle"}</strong><span>{"能力注册、解析、执行与退役" if zh else "Capability registration, resolution, execution and retirement"}</span></figcaption></figure><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 10</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-data-lineage.svg')}">{atlas_picture(page, "data-lineage", zh)}</a><figcaption><strong>{"数据血缘与溯源" if zh else "Data Lineage & Provenance"}</strong><span>{"从原始来源到研究报告的版本追踪" if zh else "Versioned traceability from source to research report"}</span></figcaption></figure><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 11</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-runtime-lifecycle.svg')}">{atlas_picture(page, "runtime-lifecycle", zh)}</a><figcaption><strong>{"运行时执行生命周期" if zh else "Runtime Execution Lifecycle"}</strong><span>{"授权、隔离、检查点与可恢复执行" if zh else "Authorization, isolation, checkpoints and resumable execution"}</span></figcaption></figure><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 12</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-deployment-topology.svg')}">{atlas_picture(page, "deployment-topology", zh)}</a><figcaption><strong>{"部署拓扑" if zh else "Deployment Topology"}</strong><span>{"应用、API、工作节点、存储与观测组件" if zh else "Applications, APIs, workers, storage and observability"}</span></figcaption></figure><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 15</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-observability-model.svg')}">{atlas_picture(page, "observability-model", zh)}</a><figcaption><strong>{"可观测性与审计模型" if zh else "Observability & Audit Model"}</strong><span>{"研究运行的追踪、指标、日志和审计" if zh else "Traces, metrics, logs and audit across research runs"}</span></figcaption></figure><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 16</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-integration-boundary.svg')}">{atlas_picture(page, "integration-boundary", zh)}</a><figcaption><strong>{"集成与适配边界" if zh else "Integration & Adapter Boundary"}</strong><span>{"外部系统通过适配器接入稳定契约" if zh else "External systems integrated through adapters and stable contracts"}</span></figcaption></figure></div><p class="atlas-hint">{"横向浏览 · 点击图形查看原始 SVG" if zh else "Browse horizontally · open a figure to inspect its SVG"}</p></section>
<section class="atlas-chapter" id="atlas-group-3"><h2>{"可信与治理" if zh else "Trust & governance"}</h2><div class="atlas-strip"><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 07</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-trust-boundaries.svg')}">{atlas_picture(page, "trust-boundaries", zh)}</a><figcaption><strong>{"可信性与安全边界" if zh else "Trust & Safety Boundaries"}</strong><span>{"权限、审批、复现与安全控制" if zh else "Permissions, approvals, reproducibility and safety"}</span></figcaption></figure><figure class="atlas-card"><div class="atlas-card-head"><span>FIG. 17</span><span>INGOT / ATLAS</span></div><a href="{rel(page, 'assets/diagrams/atlas-governance-model.svg')}">{atlas_picture(page, "governance-model", zh)}</a><figcaption><strong>{"治理与人工监督" if zh else "Governance & Human Oversight"}</strong><span>{"最小权限、人工审批和事件响应" if zh else "Least privilege, human approval and incident response"}</span></figcaption></figure></div><p class="atlas-hint">{"横向浏览 · 点击图形查看原始 SVG" if zh else "Browse horizontally · open a figure to inspect its SVG"}</p></section>
<section class="principle-section">
  <span class="section-no">03 — THE STANDARD</span>
  <div class="principle-quote">{"科学结论，必须经得起证据的追问。" if zh else "A scientific claim must survive the scrutiny of evidence."}</div>
  <div class="principle-meta"><span>REPRODUCIBILITY</span><span>TRACEABILITY</span><span>FALSIFIABILITY</span><span>HUMAN OVERSIGHT</span></div>
</section>
<section class="roadmap-section">
  <div><span class="section-no">04 — WHAT'S NEXT</span><h2>{"从可信基础开始，逐步走向自主研究。" if zh else "Build the foundations.<br>Earn autonomy."}</h2></div>
  <div class="roadmap-copy"><p>{"当前优先建立统一科学对象、数据治理、可复现计算与证据追踪。自主研究和实验闭环将随着真实能力与验证逐步推进。" if zh else "The immediate priority is a sound scientific object model, data governance, reproducible computation and evidence traceability. Autonomous research and experimental loops will follow only as capabilities are implemented and validated."}</p>{link(page, docs+"roadmap/index.html", "阅读研发路线 ↗" if zh else "READ THE ROADMAP ↗", "text-link")}</div>
</section>
</main>"""
    write(page, shell(page, zh, "科学发现引擎" if zh else "Scientific Discovery Engine", body))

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
    atlas_names = ["research-loop","capability-map","evidence-graph","compute-landscape","domain-ecosystem","scientific-objects","trust-boundaries","dependency-map","plugin-lifecycle","data-lineage","runtime-lifecycle","deployment-topology","experiment-design","evaluation-framework","observability-model","integration-boundary","governance-model","system-context","scientific-state-machine","research-sequence","scientific-data-model"]
    atlas = ""
    if source.startswith("ARCHITECTURE"):
        plates = "".join(f'<figure class="docs-atlas-figure">{atlas_picture(page,name,zh)}</figure>' for name in atlas_names)
        atlas = f'<section class="docs-atlas"><h2>{"架构图谱" if zh else "Architecture Atlas"}</h2><p>{"21 张互补图示，覆盖系统上下文、研究状态、时序、数据模型、运行时、部署、评估与治理。" if zh else "Twenty-one complementary views cover system context, research states, sequences, data models, runtime, deployment, evaluation and governance."}</p><div class="docs-atlas-grid">{plates}</div></section>'
    content=f'<main id="content" class="docs"><aside class="sidebar"><nav aria-label="Documentation">{"".join(sidebar)}</nav></aside><article>{html}{atlas}</article></main>'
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
