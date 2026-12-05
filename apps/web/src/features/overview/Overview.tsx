import React from "react";
import type {WorkbenchState} from "../../types/workbench";
import {ReportTable} from "../evidence/ReportTable";

export function Overview({projects,datasets,reports,question,method,current,navigate,openReport}: Pick<WorkbenchState, "projects" | "datasets" | "reports" | "question" | "method" | "current" | "navigate" | "openReport">){
 return <><div className="metrics">{[['研究项目',projects.length],['当前数据集',datasets.length],['科研报告',reports.length]].map(([n,v])=><div className="panel" key={n}><small>{n}</small><strong>{v}</strong></div>)}</div><section><h2>研究任务</h2><p>{current?.question??'创建研究项目，定义科研问题。'}</p><div className="actions"><button onClick={()=>navigate('projects')}>研究项目</button><button className="secondary" onClick={()=>navigate('data')}>工业数据</button></div></section><section><h2>研究流程</h2><div className="research-flow">{[['projects','定义研究问题',!!current],['data','导入工业数据',datasets.length>0],['model','科学计算',reports.some(r=>r.method==='regression'||r.method==='multivariate')],['discovery','假设评估',reports.some(r=>r.method==='hypotheses')],['reports','科研证据',reports.length>0]].map(([key,label,done])=><button key={String(key)} className="secondary" onClick={()=>navigate(String(key))}><small>{done?'已有记录':'待开展'}</small>{String(label)}</button>)}</div></section><section><h2>近期科研报告</h2><ReportTable reports={reports} openReport={openReport}/></section></>;
}
