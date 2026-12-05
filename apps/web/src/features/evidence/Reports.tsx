import { Button } from "../../components/ui/button";
import {useEffect, useRef} from "react";
import type {WorkbenchState} from "../../types/workbench";
import {methods,sourceLabel} from "../../types/labels";
import {api} from "../../services/api";
import type {Verification} from "../../types/research";
import {Results} from "./Results";

import {ReportTable} from "./ReportTable";

import {QualityChart} from "../../components/charts/QualityChart";

export function Reports({datasets,reports,active,verified,setVerified,busy,path,run,exportReport,openReport}: Pick<WorkbenchState, "datasets" | "reports" | "active" | "verified" | "setVerified" | "busy" | "path" | "run" | "exportReport" | "openReport">){
 const detailTitle = useRef<HTMLHeadingElement>(null);
 useEffect(() => { if (active) detailTitle.current?.focus(); }, [active]);

 return <>{active&&<section className="report-detail"><div className="section-head"><h2 ref={detailTitle} tabIndex={-1}>{methods[active.method]??active.method}</h2><div className="actions"><Button size="xs" variant="outline" type="button" className="secondary" onClick={()=>exportReport(active)}>导出 JSON</Button><Button size="xs" variant="default" type="button" disabled={busy} onClick={()=>void run(async()=>setVerified(await api<Verification>(path+'/reports/'+active.id+'/verify')))}>验证完整性</Button></div></div><p>{sourceLabel(active.source_kind)}</p><details><summary>来源与分区</summary><p className="hash">报告编号：{active.id}</p>{active.partition_columns_checked && <p>分区检查：{active.partition_columns_checked.length
      ? active.partition_columns_checked.map(column => column === 'batch_id' ? '批次 ID' : '样本 ID').join('、') + '无重叠'
      : '仅检查观测 ID，无批次或样本字段'}。统计独立性未验证。</p>}<h3>关联数据集</h3>{active.dataset_ids?.map(id=><p className="hash" key={id}>{datasets.find(d=>d.id===id)?.name??id}</p>)}</details>{active.method==='profile'&&<QualityChart report={active}/>}
 {verified&&<div className="verification">报告完整性：{verified.report_integrity?'通过':'未通过'} · 数据完整性：{verified.dataset_integrity?'通过':'未通过'}<p>计算重放：{verified.replay_verified === true ? '通过' : '未确认'} · 科学有效性未独立验证</p></div>}<h3>科研结果</h3><Results method={active.method} report={active.report}/></section>}<section><h2>报告台账</h2><ReportTable reports={reports} openReport={openReport}/></section></>;
}
