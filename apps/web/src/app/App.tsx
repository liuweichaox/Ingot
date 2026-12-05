import {PanelRight} from "lucide-react";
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
import {api} from '../services/api';
const Reports = lazy(() => import("../features/evidence/Reports")
 .then(module => ({default: module.Reports})));

export function App(){
 const {
  projects, selected, tab, datasets, reports, active, verified, setVerified, busy, error,
  assistant, setAssistant, current, path, run, refresh, choose, navigate, openNewProject,
  openReport, exportReport,
 } = useWorkbench();
 const pageTitle = useRef<HTMLHeadingElement>(null);
 const currentPage = tab;
 const showSettings = tab === "settings";
 const showAssistant = assistant && !showSettings;

 useEffect(() => {
  if (showSettings) pageTitle.current?.focus();
 }, [showSettings]);
 return (
  <div className={showAssistant ? "shell with-assistant" : "shell"}>
   <aside className="sidebar">
    <div className="brand">
     <img className="brand-mark" src={new URL("../../../../assets/branding/ingot-mark.svg", import.meta.url).href} alt="" />
     <div>Ingot</div>
    </div>
    <nav aria-label="工作台导航">
     {navigation.map(group => (
      <div className="nav-group" key={group.label}>
       <p>{group.label}</p>
       {group.items.map(({key, path: href, label, icon: Icon}) => (
        <a key={key} href={href} aria-current={currentPage === key ? "page" : undefined}
         onClick={event => {
          if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
          event.preventDefault();
          navigate(key);
         }}>
         <Icon aria-hidden="true" size={16} strokeWidth={1.7}/><span>{label}</span>
        </a>
       ))}
      </div>
     ))}
    </nav>
   </aside>
 <main><header className="topbar"><div className="context"><small>研究项目</small><NativeSelect aria-label="当前研究项目" className="project-select" size="sm" disabled={busy}
   value={selected} onChange={event => choose(event.target.value)}>
   <NativeSelectOption value="">选择项目</NativeSelectOption>
   {projects.map(project => <NativeSelectOption key={project.id} value={project.id}>{project.title}</NativeSelectOption>)}
  </NativeSelect></div>{!showSettings&&<Button size="sm" variant="outline" type="button" onClick={()=>setAssistant(!assistant)} aria-expanded={showAssistant}><PanelRight aria-hidden="true"/>模型工具</Button>}</header>
 <div className="workspace" data-page={currentPage}><div className="heading"><h1 ref={pageTitle} tabIndex={-1}>{modules.find(module => module.key === currentPage)?.label}</h1>{!showSettings&&busy&&<span role="status">正在处理…</span>}</div>
 {showSettings&&<Settings/>}
 <div className="workspace-content" hidden={showSettings}>
 {error&&<Alert variant="destructive" className="workbench-alert">{error}</Alert>}
 {tab==='overview'&&<Overview datasets={datasets} reports={reports} current={current} navigate={navigate} openReport={openReport}/>}
 <div className="workflow-content" hidden={tab !== 'projects'}>
  <Projects projects={projects} selected={selected} busy={busy} run={run} choose={choose} openNewProject={openNewProject}/>
 </div>
 <div className="workflow-content" hidden={tab !== 'data'}>
  <Datasets key={selected} selected={selected} datasets={datasets} busy={busy} path={path} run={run} refresh={refresh} openReport={openReport}/>
 </div>
 <div className="workflow-content" hidden={tab !== 'model' && tab !== 'discovery'}>
  <Analysis key={selected} selected={selected} tab={tab} datasets={datasets} busy={busy} path={path} run={run} refresh={refresh} openReport={openReport}/>
 </div>
 {tab==='reports'&&<Suspense fallback={<p role="status">正在加载报告…</p>}><Reports datasets={datasets} reports={reports} active={active} verified={verified} setVerified={setVerified} busy={busy} path={path} run={run} exportReport={exportReport} openReport={openReport}/></Suspense>}
 {tab==='experiments'&&(selected?<Experiments key={selected} datasets={datasets} reports={reports} path={path} busy={busy} run={run} refresh={()=>refresh(selected)} api={api}/>:<section>请选择研究项目</section>)}
 {(tab==='autonomy'||tab==='monitor')&&(selected?<ResearchTasks key={selected} datasets={datasets} path={path} busy={busy} run={run} api={api} monitor={tab==='monitor'}/>:<section>请选择研究项目</section>)}
 {tab==='knowledge'&&(selected?<Knowledge key={selected} path={path} busy={busy} run={run} api={api}/>:<section>请选择研究项目</section>)}
 </div>
 </div></main>{showAssistant&&<aside className="assistant"><div className="section-head"><h2>模型工具</h2><Button size="xs" variant="ghost" type="button" className="quiet" onClick={()=>setAssistant(false)}>关闭</Button></div><h3>研究上下文</h3><p>{current?.title??'未选择项目'}</p><p>{current?.question}</p>{selected&&<Knowledge key={selected} path={path} busy={busy} run={run} api={api} searchOnly/>}{selected&&<AssistantView key={selected} api={api} run={run} busy={busy} path={path} datasets={datasets} question={current?.question??""} reports={reports} refresh={()=>refresh(selected)}/>}</aside>}
  </div>
 );
}
