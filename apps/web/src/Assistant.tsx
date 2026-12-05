import {useEffect,useState} from 'react';
type Settings={configured:boolean;model:string;scope:string;max_output_tokens:number};
type Props={api:<T>(path:string,body?:unknown)=>Promise<T>;run:(fn:()=>Promise<void>)=>Promise<void>;busy:boolean};
export function SettingsView({api,run,busy}:Props){
 const [s,setS]=useState<Settings|null>(null);
 const refresh=async()=>setS(await api<Settings>('settings'));
 useEffect(()=>{void run(refresh)},[]);
 return <section><h2>模型服务设置</h2><p>{s?.configured?'已配置（尚未测试连接）':'未配置'}</p><p>模型：{s?.model||'—'} · 输出上限：{s?.max_output_tokens??512} tokens</p><p>在 API 服务环境中设置 INGOT_MODEL_ENDPOINT、INGOT_MODEL_NAME、INGOT_MODEL_API_KEY，重启服务。密钥不会返回浏览器。</p><button disabled={busy} onClick={()=>void run(refresh)}>刷新配置状态</button></section>;
}
export function AssistantView({api,run,busy,path,datasets,question,refresh}:Props&{path:string;datasets:{id:string;name:string}[];question:string;refresh:()=>Promise<void>}){
 const [id,setId]=useState(''),[q,setQ]=useState(question),[knowledge,setKnowledge]=useState(false),[consent,setConsent]=useState(false),[result,setResult]=useState<Record<string,unknown>|null>(null);
 return <section><h3>生成科研建议</h3><form onSubmit={e=>{e.preventDefault();void run(async()=>{const r=await api<{report:Record<string,unknown>}>(path+'/assistant/suggest',{dataset_id:id,question:q,include_knowledge:knowledge,consent});setResult(r.report);setConsent(false);await refresh()})}}><label>数据集<select required value={id} onChange={e=>{setId(e.target.value);setConsent(false);setResult(null)}}><option value="">请选择</option>{datasets.map(d=><option key={d.id} value={d.id}>{d.name}</option>)}</select></label><label>科研问题<textarea required maxLength={2000} value={q} onChange={e=>{setQ(e.target.value);setConsent(false)}}/></label><label><input type="checkbox" checked={knowledge} onChange={e=>{setKnowledge(e.target.checked);setConsent(false)}}/>包含匹配的已审查知识</label><label><input type="checkbox" checked={consent} onChange={e=>setConsent(e.target.checked)}/>同意向配置的模型服务发送问题、变量定义、数据行数及所选知识内容（不发送原始 CSV）</label><button disabled={busy||!id||!consent}>生成建议</button></form>{result&&<><p>模型建议，不是科学证据；须人工审查，不自动执行。</p><pre>{JSON.stringify(result,null,2)}</pre></>}</section>;
}
