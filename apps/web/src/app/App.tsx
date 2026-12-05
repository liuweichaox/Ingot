import React from 'react';
import {Overview} from '../features/overview/Overview';
import {Projects} from '../features/projects/Projects';
import {Datasets} from '../features/data/Datasets';
import {Analysis} from '../features/analysis/Analysis';
import {Reports} from '../features/evidence/Reports';
import {useWorkbench} from './useWorkbench';
import {Experiments} from '../features/experiments/Experiments';
import {ResearchTasks} from '../features/autonomy/ResearchTasks';
import {Knowledge} from '../features/knowledge/Knowledge';
import {AssistantView,SettingsView} from '../features/assistant/Assistant';
import {modules} from './navigation';
import {api} from '../services/api';
export function App(){
 const {projects,selected,setSelected,tab,setTab,datasets,reports,active,setActive,verified,setVerified,title,setTitle,question,setQuestion,name,setName,csv,setCsv,obs,setObs,source,setSource,variables,setVariables,training,setTraining,validation,setValidation,method,setMethod,features,setFeatures,threshold,setThreshold,preview,setPreview,busy,error,assistant,setAssistant,importOpen,setImportOpen,current,train,path,run,refresh,choose,navigate,openReport,exportReport}=useWorkbench();
 return <div className={'shell'+(assistant?' with-assistant':'')}><aside className="sidebar"><div className="brand"><img className="brand-mark" src={new URL("../../../../assets/branding/ingot-mark-dark.svg", import.meta.url).href} alt="" /><div>Ingot<small>工业科学发现引擎</small></div></div><nav>{modules.map(([key,label,icon])=><button key={key} disabled={busy} aria-current={tab===key?'page':undefined} onClick={()=>navigate(key)}><span>{icon}</span>{label}</button>)}<button disabled={busy} aria-current={tab==='reports'?'page':undefined} onClick={()=>navigate('reports')}><span>▧</span>科研证据</button></nav><footer>本地科研工作台</footer></aside>
 <main><header className="topbar"><div className="context"><small>研究项目</small><select aria-label="当前研究项目" disabled={busy} value={selected} onChange={e=>choose(e.target.value)}><option value="">选择项目</option>{projects.map(p=><option key={p.id} value={p.id}>{p.title}</option>)}</select></div><button className="secondary" onClick={()=>setAssistant(!assistant)} aria-expanded={assistant}>✧ AI 科研助手</button></header>
 <div className="workspace"><div className="heading"><div><small>科研工作台 / {current?.title??'全部项目'}</small><h1>{modules.find(m=>m[0]===tab)?.[1]??'科研证据'}</h1></div>{busy&&<span role="status">正在处理…</span>}</div>{error&&<div role="alert" className="error">{error}</div>}
 {tab==='overview'&&<Overview projects={projects} datasets={datasets} reports={reports} question={question} method={method} current={current} navigate={navigate} openReport={openReport}/>}
 {tab==='projects'&&<Projects projects={projects} setSelected={setSelected} setTab={setTab} setActive={setActive} setVerified={setVerified} title={title} setTitle={setTitle} question={question} setQuestion={setQuestion} setName={setName} setCsv={setCsv} setTraining={setTraining} setValidation={setValidation} setFeatures={setFeatures} setPreview={setPreview} busy={busy} run={run} refresh={refresh} choose={choose}/>}
 {tab==='data'&&<Datasets selected={selected} datasets={datasets} name={name} setName={setName} csv={csv} setCsv={setCsv} obs={obs} setObs={setObs} source={source} setSource={setSource} variables={variables} setVariables={setVariables} preview={preview} setPreview={setPreview} busy={busy} importOpen={importOpen} setImportOpen={setImportOpen} path={path} run={run} refresh={refresh} openReport={openReport}/>}
 {(tab==='model'||tab==='discovery')&&<Analysis selected={selected} tab={tab} datasets={datasets} name={name} variables={variables} training={training} setTraining={setTraining} validation={validation} setValidation={setValidation} method={method} setMethod={setMethod} features={features} setFeatures={setFeatures} threshold={threshold} setThreshold={setThreshold} busy={busy} train={train} path={path} run={run} refresh={refresh} openReport={openReport}/>}
 {tab==='reports'&&<Reports datasets={datasets} reports={reports} active={active} verified={verified} setVerified={setVerified} name={name} method={method} busy={busy} path={path} run={run} exportReport={exportReport} openReport={openReport}/>}
 {tab==='experiments'&&(selected?<Experiments key={selected} datasets={datasets} reports={reports} path={path} busy={busy} run={run} refresh={()=>refresh(selected)} api={api}/>:<section>请选择研究项目</section>)}
 {(tab==='autonomy'||tab==='monitor')&&(selected?<ResearchTasks key={selected} datasets={datasets} path={path} busy={busy} run={run} api={api} monitor={tab==='monitor'}/>:<section>请选择研究项目</section>)}
 {tab==='knowledge'&&(selected?<Knowledge key={selected} path={path} busy={busy} run={run} api={api}/>:<section>请选择研究项目</section>)}
 {tab==='settings'&&<SettingsView api={api} run={run} busy={busy}/>}
 </div></main>{assistant&&<aside className="assistant"><div className="section-head"><h2>AI 科研助手</h2><button className="quiet" onClick={()=>setAssistant(false)}>关闭</button></div><h3>研究上下文</h3><p>{current?.title??'未选择项目'}</p><p>{current?.question}</p>{selected&&<Knowledge key={selected} path={path} busy={busy} run={run} api={api} searchOnly/>}{selected&&<AssistantView key={selected} api={api} run={run} busy={busy} path={path} datasets={datasets} question={current?.question??""} reports={reports} refresh={()=>refresh(selected)}/>}</aside>}</div>
}
