import React from "react";
import type {WorkbenchState} from "../../types/workbench";
import {api} from "../../services/api";
import type {Project,Dataset,Evidence,Verification} from "../../types/research";

export function Projects({projects,setSelected,setTab,setActive,setVerified,title,setTitle,question,setQuestion,setName,setCsv,setTraining,setValidation,setFeatures,setPreview,busy,run,refresh,choose}: Pick<WorkbenchState, "projects" | "setSelected" | "setTab" | "setActive" | "setVerified" | "title" | "setTitle" | "question" | "setQuestion" | "setName" | "setCsv" | "setTraining" | "setValidation" | "setFeatures" | "setPreview" | "busy" | "run" | "refresh" | "choose">){
 return <><section><h2>创建研究项目</h2><form onSubmit={e=>{e.preventDefault();void run(async()=>{const p=await api<Project>('projects',{title,question});setSelected(p.id);setTitle('');setQuestion('');setActive(null);setVerified(null);setPreview(null);setTraining('');setValidation('');setFeatures([]);setCsv('');setName('');await refresh(p.id);setTab('data')})}}><label>项目名称<input required maxLength={200} value={title} onChange={e=>setTitle(e.target.value)}/></label><label>科研问题<textarea required maxLength={2000} value={question} onChange={e=>setQuestion(e.target.value)}/></label><button disabled={busy}>创建项目</button></form></section><section><h2>项目列表</h2>{projects.map(p=><div className="item" key={p.id}><div><b>{p.title}</b><p>{p.question}</p><small>{p.status}</small></div><button className="secondary" disabled={busy} onClick={()=>choose(p.id)}>选择</button></div>)}</section></>;
}
