import {lazy, Suspense} from "react";
import {useEffect, useState, type FormEvent} from "react";
import {useTranslation} from "react-i18next";
import {Button} from "../../components/ui/button";
import {Input} from "../../components/ui/input";
import {Textarea} from "../../components/ui/textarea";
import {Card, CardHeader, CardTitle, CardContent} from "../../components/ui/card";
import {Badge} from "../../components/ui/badge";
import {api} from "../../services/api";

const SignalPlot = lazy(()=>import("./SignalPlot").then(module=>({default:module.SignalPlot})));
type Reading = {device:string;method:string;metric:string;value:number;recorded_at:string};
type Sample = {sample:string;cavity:string;screening:string;readings:Reading[]};
type Cycle = {
 cycle:string;product:string;revision:string;status:string;recipe:string;
 machine:string;mold:string;glass:string;lot:string;parameters:Record<string,string>;
 thickness_mm:number;tolerance_mm:number;s1_limit_um:number;s2_limit_um:number;
 signals?:{rows:number;channels:string[]};samples:Sample[];
};

export function Molding() {
 const {i18n}=useTranslation();
 const l=(en:string,zh:string)=>i18n.resolvedLanguage==="zh-CN"?zh:en;
 const [records,setRecords]=useState<Cycle[]>([]);
 const [busy,setBusy]=useState(false);
 const [message,setMessage]=useState("");
 const [mode,setMode]=useState(0);
 const [query,setQuery]=useState("");
 const actions=[l("Record cycle","登记模压"),l("Add sample","登记样品"),l("Inspect","录入检测")];
 const metrics:Record<string,string>={thickness_mm:l("Center thickness (mm)","中心厚度 (mm)"),s1_pv_um:"S1 PV (μm)",s2_pv_um:"S2 PV (μm)"};
 const labels:Record<string,string>={within:l("Within limits","初筛达标"),outside:l("Outside limits","超差"),review:l("Review retests","复测冲突"),pending:l("Incomplete","待检测")};
 const fields=[
  {cycle:l("Cycle ID","模压编号"),product:l("Product","产品型号"),revision:l("Drawing revision","图纸版本"),glass:l("Glass grade","玻璃牌号"),lot:l("Material lot","材料批次"),mold:l("Mold ID + revision","模具编号及版本"),machine:l("Machine","设备编号"),recipe:l("Recipe ID + revision","配方编号及版本"),thickness_mm:metrics.thickness_mm,tolerance_mm:l("Tolerance ± mm","公差 ± mm"),s1_limit_um:"S1 PV ≤ (μm)",s2_limit_um:"S2 PV ≤ (μm)"},
  {cycle:l("Cycle ID","模压编号"),sample:l("Sample ID","样品编号"),cavity:l("Cavity","模穴编号")},
  {sample:l("Sample ID","样品编号"),device:l("Instrument","检测设备"),method:l("Method, aperture and reference","方法、口径及基准"),value:l("Measured value","实测值")}
 ];
 useEffect(()=>{api<Cycle[]>("molding").then(setRecords).catch(e=>setMessage(String(e)))},[]);
 async function submit(e:FormEvent<HTMLFormElement>){
  e.preventDefault();
  const form=e.currentTarget;
  const data:Record<string,unknown>={};
  new FormData(form).forEach((value,key)=>{data[key]=value});
  setBusy(true);
  setMessage("");
  try{
   if(mode===0){
    const pairs=String(data.parameters).trim().split(/\r?\n/).map(line=>{
     const pos=line.indexOf("=");
     if(pos<1) throw Error(l("Use name=value per line","每行填写 参数名=值"));
     return [line.slice(0,pos).trim(),line.slice(pos+1).trim()];
    });
    if(new Set(pairs.map(p=>p[0])).size!==pairs.length) throw Error(l("Duplicate parameter","参数重复"));
    data.parameters=Object.fromEntries(pairs);
    data.trace=await (data.trace as File).text();
   }
   await api("molding",data);
   form.reset();
   setQuery("");
   setMessage(l("Saved","已保存"));
   setRecords(await api<Cycle[]>("molding"));
  }catch(err){setMessage(String(err))}finally{setBusy(false)}
 }
 const cycles=records.filter(c=>JSON.stringify(c).toLowerCase().includes(query.toLowerCase()));
 return <section>
  <div className="section-head"><div className="actions">{actions.map((a,i)=>
   <Button key={i} size="sm" disabled={busy} variant={mode===i?"default":"outline"} onClick={()=>{setMode(i);setMessage("")}}>{a}</Button>
  )}</div><Button size="sm" variant="outline" render={<a href="/api/molding?include_trace=true" download="molding.json"/>} nativeButton={false}>{l("Export all + signals","导出全部记录和曲线")}</Button></div>
  <Card><CardHeader><CardTitle>{actions[mode]}</CardTitle></CardHeader><CardContent>
   <form key={mode} onSubmit={submit}>
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
    {mode===2&&<label>{l("Metric","检测项目")}<select name="metric">{Object.entries(metrics).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>}
    {Object.entries(fields[mode]).map(([k,v])=><label key={k}>{v}
     <Input name={k} required type={/_(mm|um)$|^value$/.test(k)?"number":"text"} step="any" maxLength={120}/>
    </label>)}
    </div>
    {mode===0&&<>
     <label>{l("Full recipe · one name=value with units per line","整套工艺参数 · 每行 参数名=值（含单位）")}
      <Textarea name="parameters" required placeholder={l("Parameter=value unit","参数名称=数值 单位")}/></label>
     <label>{l("Optional sensor CSV · time_s first, then numeric channels","可选模压曲线 CSV · 首列 time_s，后续为数值通道")}<Input type="file" name="trace" accept=".csv"/></label>
     <label>{l("Status","状态")} <select name="status"><option value="completed">{l("Completed","完成")}</option><option value="interrupted">{l("Interrupted","中断")}</option></select></label>
    </>}
    <div className="actions"><Button size="sm" type="submit" disabled={busy}>{l("Save","保存")}</Button><span role="status">{message}</span></div>
   </form>
  </CardContent></Card>
  <p>{l("Drawing limits screen three metrics only. Confirm measurement conditions before release.","仅初筛中心厚度及两面 PV。放行前请人工核对测量条件和完整标准。")}</p>
  <Input type="search" placeholder={l("Find cycles, products, samples or instruments","搜索模压、产品、样品或仪器")} value={query} onChange={e=>setQuery(e.target.value)}/>
  {cycles.map(c=><Card key={c.cycle}>
   <CardHeader><CardTitle>{c.cycle} · {c.product} / {c.revision} · {c.status}</CardTitle></CardHeader>
   <CardContent>
    <p>{c.glass} / {c.lot} · {c.machine} · {c.mold} · {c.recipe}</p>
    <p>{c.thickness_mm} ± {c.tolerance_mm} mm · S1 PV ≤ {c.s1_limit_um} μm · S2 PV ≤ {c.s2_limit_um} μm</p>
    <details><summary>{l("Recipe & signals","工艺参数与模压数据")}</summary>
     {Object.entries(c.parameters).map(([k,v])=><div key={k}>{k} = {v}</div>)}
     {c.signals&&<p>{c.signals.rows} × {c.signals.channels.join(", ")}</p>}
    </details>
    {c.signals && <Suspense fallback={<span>…</span>}><SignalPlot cycle={c.cycle} channels={c.signals.channels}/></Suspense>}
    {c.samples.map(s=><div key={s.sample}>
     <h3>{s.sample} · {l("Cavity","模穴")} {s.cavity} <Badge variant={["review","outside"].includes(s.screening)?"destructive":"secondary"}>{labels[s.screening]}</Badge></h3>
     {s.readings.map(r=><p key={r.recorded_at}>{metrics[r.metric]} · {r.value} · {r.device} · {r.method} · {new Date(r.recorded_at).toLocaleString()}</p>)}
    </div>)}
   </CardContent>
  </Card>)}
 </section>
}
