import React from "react";
import type {WorkbenchState} from "../../types/workbench";
import {methods,sourceLabel} from "../../types/labels";
import {api} from "../../services/api";
import type {Project,Dataset,Evidence,Verification} from "../../types/research";
import {Results} from "./Results";
import {QualityChart} from "../../components/charts/QualityChart";
import {ReportTable} from "./ReportTable";

export function Reports({datasets,reports,active,verified,setVerified,name,method,busy,path,run,exportReport,openReport}: Pick<WorkbenchState, "datasets" | "reports" | "active" | "verified" | "setVerified" | "name" | "method" | "busy" | "path" | "run" | "exportReport" | "openReport">){
 return <><section><h2>历史证据报告</h2><ReportTable reports={reports} openReport={openReport}/></section>{active&&<section><div className="section-head"><h2>{methods[active.method]??active.method}</h2><div className="actions"><button className="secondary" onClick={()=>exportReport(active)}>导出 JSON</button><button disabled={busy} onClick={()=>void run(async()=>setVerified(await api<Verification>(path+'/reports/'+active.id+'/verify')))}>验证完整性</button></div></div><p>{sourceLabel(active.source_kind)} · {active.id}</p>{active.method==='profile'&&<QualityChart report={active}/>}<h3>关联数据集</h3>{active.dataset_ids?.map(id=><p className="hash" key={id}>{datasets.find(d=>d.id===id)?.name??id}</p>)}{verified&&<div className="verification">报告完整性：{verified.report_integrity?'通过':'未通过'} · 数据完整性：{verified.dataset_integrity?'通过':'未通过'}<p>科学有效性未独立验证</p></div>}<h3>科研结果</h3><Results method={active.method} report={active.report}/></section>}</>;
}
