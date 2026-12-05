import { NativeSelect, NativeSelectOption } from "../../components/ui/native-select";
import { Input as TextInput } from "../../components/ui/input";
import { Button } from "../../components/ui/button";
import {useEffect, useState} from "react";
import type {WorkbenchState} from "../../types/workbench";
import {methods} from "../../types/labels";
import {api} from "../../services/api";
import type {Evidence} from "../../types/research";

type AnalysisProps = Pick<WorkbenchState, "selected" | "tab" | "datasets" | "busy" | "path" | "run" | "refresh" | "openReport">;

export function Analysis({selected, tab, datasets, busy, path, run, refresh, openReport}: AnalysisProps) {
 const [training, setTraining] = useState("");
 const [validation, setValidation] = useState("");
 const [method, setMethod] = useState(tab === "discovery" ? "hypotheses" : "regression");
 const [features, setFeatures] = useState<string[]>([]);
 const [threshold, setThreshold] = useState(0.3);
 const train = datasets.find(dataset => dataset.id === training);

 useEffect(() => {
  if (tab === "model" || tab === "discovery") {
   setMethod(tab === "discovery" ? "hypotheses" : "regression");
   setFeatures([]);
  }
 }, [tab]);

 if (!selected) return <section><p>请先选择研究项目。</p></section>;
 return <section className="analysis-form form-surface"><h2>方法与数据</h2><form onSubmit={e=>{e.preventDefault();void run(async()=>{const r=await api<Evidence>(path+'/dataset-analysis',{training_id:training,validation_id:validation,method,features,threshold});await refresh(selected);openReport(r)})}}><label className="field-short">研究方法<NativeSelect className="w-full" value={method} onChange={e=>{setMethod(e.target.value);setFeatures([])}}>{(tab==='discovery'?['hypotheses']:['regression','multivariate']).map(m=><NativeSelectOption key={m} value={m}>{methods[m]}</NativeSelectOption>)}</NativeSelect></label><div className="fields"><label>训练数据集<NativeSelect className="w-full" value={training} onChange={e=>{setTraining(e.target.value);setValidation('');setFeatures([])}}><NativeSelectOption value="">选择训练集</NativeSelectOption>{datasets.map(d=><NativeSelectOption key={d.id} value={d.id}>{d.name}</NativeSelectOption>)}</NativeSelect></label><label>独立验证集<NativeSelect className="w-full" disabled={!train} value={validation} onChange={e=>setValidation(e.target.value)}><NativeSelectOption value="">选择验证集</NativeSelectOption>{datasets.filter(d=>d.id!==training&&d.schema_sha256===train?.schema_sha256&&d.source_kind===train?.source_kind).map(d=><NativeSelectOption key={d.id} value={d.id}>{d.name}</NativeSelectOption>)}</NativeSelect></label></div><fieldset><legend>特征变量</legend>{!train&&<p className="muted">选择训练集后可查看特征变量。</p>}<div className="checks">{train?.variables.filter(v=>v.role==='feature').map(v=><label key={v.name}><input type={method==='regression'?'radio':'checkbox'} name="feature" checked={features.includes(v.name)} onChange={()=>setFeatures(old=>method==='regression'?[v.name]:old.includes(v.name)?old.filter(x=>x!==v.name):[...old,v.name])}/>{v.name} ({v.unit})</label>)}</div></fieldset>{method==='hypotheses'&&<label className="field-number">效应阈值<TextInput type="number" min=".01" max=".99" step=".01" value={threshold} onChange={e=>setThreshold(Number(e.target.value))}/></label>}<Button size="xs" variant="default" type="submit" disabled={busy||!selected||!training||!validation||!features.length||(method==='regression'&&features.length!==1)}>执行科研分析</Button></form></section>;
}
