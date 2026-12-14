import {Molding} from "../features/molding/Molding";
import {NavLink, useLocation, useNavigationType} from "react-router";
import {useTranslation} from "react-i18next";
import {PanelRight, X} from "lucide-react";
import { Alert } from "../components/ui/alert";
import { Button } from "../components/ui/button";
import { NativeSelect, NativeSelectOption } from "../components/ui/native-select";
import {lazy, Suspense, useEffect, useRef} from 'react';
import {Overview} from '../features/overview/Overview';
import {Projects} from '../features/projects/Projects';
import {Datasets} from '../features/data/Datasets';
import {Analysis} from '../features/analysis/Analysis';
import {useWorkbench} from './useWorkbench';
import {Experiments} from '../features/experiments/Experiments';
import {ResearchTasks} from '../features/autonomy/ResearchTasks';
import {Knowledge} from '../features/knowledge/Knowledge';
import {AssistantView} from '../features/assistant/Assistant';
import {Settings} from '../features/settings/Settings';
import {modules, navigation} from './navigation';
import {errorMessageKey} from "../i18n/errors";
import {api} from '../services/api';
const Reports = lazy(() => import("../features/evidence/Reports")
 .then(module => ({default: module.Reports})));

export function App({page}: {page: string}){
 const {t, i18n} = useTranslation();
 const {pathname} = useLocation();
 const navigationType = useNavigationType();
 const previousPathname = useRef(pathname);
 const {
  projects, selected, tab, datasets, reports, active, reportLink, verified, setVerified, busy, error,
  assistant, setAssistant, current, path, run, refresh, choose, navigate, openNewProject, reloadProjects,
  openReport, exportReport,
 } = useWorkbench(page);
 const pageTitle = useRef<HTMLHeadingElement>(null);
 const sidebarNav = useRef<HTMLElement>(null);
 const currentPage = tab;
 const heading = modules.find(module => module.key === currentPage)?.label;
 const showSettings = tab === "settings";
 const showAssistant = assistant && tab !== "molding" && !showSettings;

 useEffect(() => {
  if (previousPathname.current !== pathname && navigationType === "PUSH") {
   window.scrollTo({top: 0});
  }
  previousPathname.current = pathname;
 }, [pathname, navigationType]);

 useEffect(() => {
  if (showSettings) pageTitle.current?.focus({preventScroll: true});
 }, [showSettings]);

 useEffect(() => {
  const nav = sidebarNav.current;
  const active = nav?.querySelector<HTMLAnchorElement>('[aria-current="page"]');
  if (!nav || !active) return;

  function revealActive() {
   if (!nav || !active || nav.scrollWidth <= nav.clientWidth) return;
   const viewport = nav.getBoundingClientRect();
   const item = active.getBoundingClientRect();
   if (item.left < viewport.left) nav.scrollLeft -= viewport.left - item.left;
   else if (item.right > viewport.right) nav.scrollLeft += item.right - viewport.right;
  }

  revealActive();
  const observer = new ResizeObserver(revealActive);
  observer.observe(nav);
  return () => observer.disconnect();
 }, [currentPage, i18n.resolvedLanguage]);

 return (
  <div className={showAssistant ? "shell with-assistant" : "shell"}>
   <aside className="sidebar">
    <div className="brand">
     <img className="brand-mark" src={new URL("../../../../assets/branding/ingot-mark.svg", import.meta.url).href} alt="" />
     <div>Ingot</div>
    </div>
    <nav ref={sidebarNav} aria-label={t("workbenchNavigation")}>
     {navigation.map(group => (
      <div className="nav-group" key={group.label}>
       <p>{t(group.label)}</p>
       {group.items.map(({key, path: href, label, icon: Icon}) => (
        <NavLink key={key} to={href} end title={t(label)}>
         <Icon aria-hidden="true" size={16} strokeWidth={1.7}/><span>{t(label)}</span>
        </NavLink>
       ))}
      </div>
     ))}
    </nav>
   </aside>
 <main><header className="topbar"><div className="topbar-inner">{tab==="molding"?<strong>{t("lensLab")}</strong>:<div className="context"><small>{t("currentProject")}</small><NativeSelect aria-label={t("currentProject")} className="project-select" size="sm" disabled={busy}
   value={selected} onChange={event => choose(event.target.value)}>
   <NativeSelectOption value="">{t("selectAProject")}</NativeSelectOption>
   {projects.map(project => <NativeSelectOption key={project.id} value={project.id}>{project.title}</NativeSelectOption>)}
  </NativeSelect></div>}<div className="actions topbar-actions">
   <NativeSelect size="sm" aria-label={t("language")} value={i18n.resolvedLanguage}
    onChange={event => void i18n.changeLanguage(event.target.value)}>
    <NativeSelectOption value="en">English</NativeSelectOption>
    <NativeSelectOption value="zh-CN">简体中文</NativeSelectOption>
   </NativeSelect>{tab!=="molding"&&!showSettings&&<Button size="sm" variant="outline" type="button" onClick={()=>setAssistant(!assistant)} aria-expanded={showAssistant} aria-controls={showAssistant ? "model-tools-panel" : undefined}><PanelRight aria-hidden="true"/>{t("modelTools")}</Button>}</div></div></header>
 <div className="workspace" data-page={currentPage}><div className="heading"><h1 ref={pageTitle} tabIndex={-1}>{heading && t(heading)}</h1>{!showSettings&&busy&&<span role="status">{t("working")}</span>}</div>
 {showSettings&&<Settings/>}
 <div className="workspace-content" hidden={showSettings}>
 {error&&<Alert variant="destructive" className="workbench-alert" role="alert">
  {t(errorMessageKey(error))}
  {error.message && <details><summary>{t("errorDetails")}</summary><p>{error.message}</p></details>}
 </Alert>}
 {tab==="molding"&&<Molding/>}
 {tab==='overview'&&<Overview run={run} busy={busy} openNewProject={openNewProject} projects={projects} datasets={datasets} reports={reports} current={current} navigate={navigate} openReport={openReport}/>}
 <div className="workflow-content" hidden={tab !== 'projects'}>
  <Projects navigate={navigate} projects={projects} selected={selected} busy={busy} run={run} choose={choose} openNewProject={openNewProject} reloadProjects={reloadProjects}/>
 </div>
 <div className="workflow-content" hidden={tab !== 'data'}>
  <Datasets key={selected} selected={selected} datasets={datasets} busy={busy} path={path} run={run} refresh={refresh} openReport={openReport}/>
 </div>
 <div className="workflow-content" hidden={tab !== 'model' && tab !== 'discovery'}>
  <Analysis navigate={navigate} key={selected} selected={selected} tab={tab} datasets={datasets} busy={busy} path={path} run={run} refresh={refresh} openReport={openReport}/>
 </div>
 {tab==='reports'&&<Suspense fallback={<section aria-busy="true"><p role="status">{t("loadingReports")}</p></section>}><Reports navigate={navigate} reportUnavailable={!!reportLink && !active && !busy && !error} datasets={datasets} reports={reports} active={active} verified={verified} setVerified={setVerified} busy={busy} path={path} run={run} exportReport={exportReport} openReport={openReport}/></Suspense>}
 {tab==='experiments'&&(selected?<Experiments key={selected} datasets={datasets} reports={reports} path={path} busy={busy} run={run} refresh={()=>refresh(selected)} api={api}/>:<section>{t("selectAResearchProject")}</section>)}
 {(tab==='autonomy'||tab==='monitor')&&(selected?<ResearchTasks key={selected} datasets={datasets} path={path} busy={busy} run={run} api={api} monitor={tab==='monitor'}/>:<section>{t("selectAResearchProject")}</section>)}
 {tab==='knowledge'&&(selected?<Knowledge key={selected} path={path} busy={busy} run={run} api={api}/>:<section>{t("selectAResearchProject")}</section>)}
 </div>
 </div></main>
 {showAssistant && <aside id="model-tools-panel" className="assistant" aria-labelledby="model-tools-title">
  <header className="assistant-header">
   <h2 id="model-tools-title">{t("modelTools")}</h2>
   <Button size="icon-sm" variant="ghost" type="button" aria-label={t("close")} onClick={() => setAssistant(false)}><X aria-hidden="true"/></Button>
  </header>
  <div className="assistant-body">
   {current ? <details className="assistant-project">
    <summary>{current.title}</summary>
    <p>{current.question}</p>
   </details> : <p>{t("noProjectSelected")}</p>}
   {selected && <>
    <AssistantView key={selected} api={api} run={run} busy={busy} path={path} datasets={datasets}
      question={current?.question ?? ""} reports={reports} refresh={() => refresh(selected)}/>
    <details className="assistant-disclosure">
     <summary>{t("searchReviewedKnowledge")}</summary>
     <Knowledge key={selected} path={path} busy={busy} run={run} api={api} searchOnly/>
    </details>
   </>}
  </div>
 </aside>}
  </div>
 );
}
