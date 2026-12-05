import { Search } from "lucide-react";
import { NativeSelect, NativeSelectOption } from "../../components/ui/native-select";
import { Input as TextInput } from "../../components/ui/input";
import { Button } from "../../components/ui/button";
import {useEffect,useState} from 'react';
type Snapshot={snapshot_id:string;claims:{id:string;statement:string;scope:string;limitations:string;status:string;evidence:{source_id:string;location:string;relation:string;note:string}[]}[];sources:{id:string;title:string;locator:string;kind:string}[]};
type Hit={claim_id:string;statement:string;scope:string;limitations:string;synthetic_only:boolean;evidence:{source:{title:string;locator:string;kind:string};reference:{location:string;relation:string;note:string}}[]};
type Props={path:string;busy:boolean;run:(fn:()=>Promise<void>)=>Promise<void>;api:<T>(path:string,body?:unknown)=>Promise<T>;searchOnly?:boolean};
const fields=[['title','来源标题'],['locator','来源地址 / DOI / 标识'],['version','来源版本'],['statement','科学主张'],['scope','适用范围'],['limitations','局限性'],['location','证据位置'],['note','证据说明']];
export function Knowledge({path,busy,run,api,searchOnly=false}:Props){
 const [snapshot,setSnapshot]=useState<Snapshot|null>(null),[entry,setEntry]=useState<Record<string,string>>({kind:'literature',relation:'supports'}),[query,setQuery]=useState(''),[hits,setHits]=useState<Hit[]|null>(null),[claim,setClaim]=useState(''),[reviewer,setReviewer]=useState(''),[rationale,setRationale]=useState(''),[decision,setDecision]=useState('accepted');
 const base=path+'/knowledge';
 useEffect(()=>{if(!searchOnly)void run(async()=>setSnapshot(await api<Snapshot>(base)))},[base,searchOnly]);
 return <>
  <div className="knowledge-search">
   <form role="search" aria-label="检索已审查知识" className="knowledge-search-form" onSubmit={event => {
    event.preventDefault();
    const keyword = query.trim();
    if (!keyword) return;
    void run(async () => {
     const response = await api<{matches: Hit[]}>(base + "/search", {query: keyword});
     setHits(response.matches);
    });
   }}>
    <TextInput type="search" aria-label="关键词" placeholder="检索已审查知识" required
     value={query} onChange={event => setQuery(event.target.value)}/>
    <Button type="submit" variant="outline" disabled={busy || !query.trim()}>
     <Search aria-hidden="true"/>检索
    </Button>
   </form>
   {hits?.length === 0 && <p role="status">没有匹配的已审查知识。</p>}
   {!!hits?.length && (
    <section aria-label="检索结果" className="knowledge-search-results">
     {hits.map(hit => (
      <div className="measurement" key={hit.claim_id}>
       <b>{hit.statement}</b>
       <p>{hit.scope}</p>
       <p>{hit.limitations}</p>
       <p>{hit.synthetic_only ? "仅合成证据" : "来源未经独立验证"}</p>
       {hit.evidence.map(({source, reference}, index) => (
        <p key={index}>{source.title} · {source.locator} · {reference.location} · {reference.relation} · {reference.note}</p>
       ))}
      </div>
     ))}
    </section>
   )}
  </div>
 {!searchOnly&&snapshot&&<><section className="form-surface"><h2>登记科学主张</h2><form className="form-grid" onSubmit={e=>{e.preventDefault();void run(async()=>{setSnapshot(await api<Snapshot>(base+'/claims',{...entry,expected:snapshot.snapshot_id,tags:[]}));setHits(null);setEntry({kind:'literature',relation:'supports'})})}}>{fields.map(([k,label])=><label key={k}>{label}<TextInput required maxLength={4096} value={entry[k]??''} onChange={e=>setEntry(old=>({...old,[k]:e.target.value}))}/></label>)}<label>来源类型<NativeSelect className="w-full" value={entry.kind} onChange={e=>setEntry(old=>({...old,kind:e.target.value}))}>{['literature','dataset','computation','protocol','synthetic'].map(k=><NativeSelectOption key={k}>{k}</NativeSelectOption>)}</NativeSelect></label><label>证据关系<NativeSelect className="w-full" value={entry.relation} onChange={e=>setEntry(old=>({...old,relation:e.target.value}))}>{['supports','contradicts','context'].map(k=><NativeSelectOption key={k}>{k}</NativeSelectOption>)}</NativeSelect></label><Button size="xs" variant="default" type="submit" disabled={busy}>登记待审查主张</Button></form></section><section><h2>知识审查</h2>{!snapshot.claims.length&&<p className="muted">暂无可审查的主张。</p>}{snapshot.claims.map(c=><div className="measurement" key={c.id}><b>{c.statement}</b><p>{c.scope} · {c.status}</p><p>{c.limitations}</p>{c.evidence.map((e,i)=><p key={i}>{snapshot.sources.find(s=>s.id===e.source_id)?.title} · {e.location} · {e.relation} · {e.note}</p>)}</div>)}{snapshot.claims.length>0&&<form onSubmit={e=>{e.preventDefault();void run(async()=>{setSnapshot(await api<Snapshot>(base+'/reviews',{expected:snapshot.snapshot_id,claim_id:claim,reviewer,rationale,decision}));setHits(null)})}}><label>主张<NativeSelect className="w-full" required value={claim} onChange={e=>setClaim(e.target.value)}><NativeSelectOption value="">请选择</NativeSelectOption>{snapshot.claims.map(c=><NativeSelectOption key={c.id} value={c.id}>{c.statement}</NativeSelectOption>)}</NativeSelect></label><label>审查人<TextInput required value={reviewer} onChange={e=>setReviewer(e.target.value)}/></label><label>依据<TextInput required value={rationale} onChange={e=>setRationale(e.target.value)}/></label><label>决定<NativeSelect className="w-full" value={decision} onChange={e=>setDecision(e.target.value)}><NativeSelectOption value="accepted">接受</NativeSelectOption><NativeSelectOption value="rejected">拒绝</NativeSelectOption><NativeSelectOption value="withdrawn">撤回</NativeSelectOption></NativeSelect></label><Button size="xs" variant="default" type="submit" disabled={busy||!claim}>保存审查</Button></form>}<details><summary>知识快照</summary><code className="hash">{snapshot.snapshot_id}</code><p>记录经本地审查，科学有效性待独立验证。</p></details></section></>}</>;
}
