import React from "react";
import type {Evidence} from "../../types/research";
import {methods,sourceLabel} from "../../types/labels";
export function ReportTable({reports,openReport}:{reports:Evidence[];openReport:(r:Evidence)=>void}){return <div className="table-wrap"><table><thead><tr><th>科研方法</th><th>来源</th><th>生成时间</th><th></th></tr></thead><tbody>{reports.map(r=><tr key={r.id}><td>{methods[r.method]??r.method}</td><td>{sourceLabel(r.source_kind)}</td><td>{new Date(r.created_at).toLocaleString()}</td><td><button className="quiet" onClick={()=>openReport(r)}>查看证据</button></td></tr>)}</tbody></table>{!reports.length&&<p className="empty">暂无科研报告</p>}</div>;}
