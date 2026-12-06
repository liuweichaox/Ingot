import {Dialog, DialogClose, DialogContent, DialogHeader, DialogTitle, DialogTrigger} from "../../components/ui/dialog";
import {errorMessageKey} from "../../i18n/errors";
import {Alert} from "../../components/ui/alert";
import {resultLabel} from "../../types/labels";
import {useTranslation} from "react-i18next";
import { Plus, Search } from "lucide-react";
import { NativeSelect, NativeSelectOption } from "../../components/ui/native-select";
import { Input as TextInput } from "../../components/ui/input";
import { Button } from "../../components/ui/button";
import {useEffect,useState} from 'react';
type Snapshot={snapshot_id:string;claims:{id:string;statement:string;scope:string;limitations:string;status:string;evidence:{source_id:string;location:string;relation:string;note:string}[]}[];sources:{id:string;title:string;locator:string;kind:string}[]};
type Hit={claim_id:string;statement:string;scope:string;limitations:string;synthetic_only:boolean;evidence:{source:{title:string;locator:string;kind:string};reference:{location:string;relation:string;note:string}}[]};
type Props={path:string;busy:boolean;run:(fn:()=>Promise<void>)=>Promise<void>;api:<T>(path:string,body?:unknown)=>Promise<T>;searchOnly?:boolean};
const fields=[['title',"sourceTitle"],['locator',"sourceUrlDoiIdentifier"],['version',"sourceVersion"],['statement',"scientificClaim"],['scope',"scope"],['limitations',"limitations"],['location',"evidenceLocation"],['note',"evidenceNote"]];
export function Knowledge({path,busy,run,api,searchOnly=false}:Props){
 const {t} = useTranslation();
 const [snapshot,setSnapshot]=useState<Snapshot|null>(null),[entry,setEntry]=useState<Record<string,string>>({kind:'literature',relation:'supports'}),[query,setQuery]=useState(''),[hits,setHits]=useState<Hit[]|null>(null),[claim,setClaim]=useState(''),[reviewer,setReviewer]=useState(''),[rationale,setRationale]=useState(''),[decision,setDecision]=useState('accepted');
 const [registerOpen, setRegisterOpen] = useState(false);
 const [registerError, setRegisterError] = useState<Error | null>(null);
 const base=path+'/knowledge';
 useEffect(()=>{if(!searchOnly)void run(async()=>setSnapshot(await api<Snapshot>(base)))},[base,searchOnly]);
 return <>
  <div className="knowledge-search">
   <form role="search" aria-label={t("searchReviewedKnowledge")} className="knowledge-search-form" onSubmit={event => {
    event.preventDefault();
    const keyword = query.trim();
    if (!keyword) return;
    void run(async () => {
     const response = await api<{matches: Hit[]}>(base + "/search", {query: keyword});
     setHits(response.matches);
    });
   }}>
    <TextInput type="search" aria-label={t("keyword")} placeholder={t("searchReviewedKnowledge")} required
     value={query} onChange={event => setQuery(event.target.value)}/>
    <Button type="submit" variant="outline" disabled={busy || !query.trim()}>
     <Search aria-hidden="true"/>{t("search") + " "}</Button>
   </form>
   {hits?.length === 0 && <p role="status">{t("noMatchingReviewedKnowledge")}</p>}
   {!!hits?.length && (
    <section aria-label={t("searchResults")} className="knowledge-search-results">
     {hits.map(hit => (
      <div className="measurement" key={hit.claim_id}>
       <b>{hit.statement}</b>
       <p>{hit.scope}</p>
       <p>{hit.limitations}</p>
       <p>{hit.synthetic_only ? t("syntheticEvidenceOnly") : t("sourceNotIndependentlyVerified")}</p>
       {hit.evidence.map(({source, reference}, index) => (
        <p key={index}>{source.title} · {source.locator} · {reference.location} · {t(resultLabel(reference.relation), {defaultValue:reference.relation})} · {reference.note}</p>
       ))}
      </div>
     ))}
    </section>
   )}
  </div>
 {!searchOnly&&snapshot&&<><section>
   <div className="section-head">
    <h2>{t("knowledgeReview")}</h2>
    <Dialog open={registerOpen} onOpenChange={open => {
     if (busy) return;
     setRegisterOpen(open);
     if (!open) setRegisterError(null);
    }}>
     <DialogTrigger render={<Button size="sm" type="button" disabled={busy}/>}>
      <Plus aria-hidden="true"/>{t("registerScientificClaim")}
     </DialogTrigger>
     <DialogContent showCloseButton={false} className="sm:max-w-2xl max-h-[calc(100dvh-2rem)] overflow-y-auto">
      <DialogHeader><DialogTitle>{t("registerScientificClaim")}</DialogTitle></DialogHeader>
      <form className="form-grid" onSubmit={event => {
         event.preventDefault();
         if (busy) return;
         setRegisterError(null);
         void run(async () => {
          try {
           setSnapshot(await api<Snapshot>(base + "/claims", {...entry, expected: snapshot.snapshot_id, tags: []}));
          } catch (cause) {
           setRegisterError(cause instanceof Error ? cause : new Error(String(cause)));
           return;
          }
          setHits(null);
          setEntry({kind: "literature", relation: "supports"});
          setRegisterOpen(false);
         });
        }}>{fields.map(([k,label])=><label key={k}>{t(label)}<TextInput required maxLength={4096} value={entry[k]??''} onChange={e=>setEntry(old=>({...old,[k]:e.target.value}))}/></label>)}<label>{t("sourceType")}<NativeSelect className="w-full" value={entry.kind} onChange={e=>setEntry(old=>({...old,kind:e.target.value}))}>{['literature','dataset','computation','protocol','synthetic'].map(k=><NativeSelectOption key={k} value={k}>{t(resultLabel(k))}</NativeSelectOption>)}</NativeSelect></label><label>{t("evidenceRelationship")}<NativeSelect className="w-full" value={entry.relation} onChange={e=>setEntry(old=>({...old,relation:e.target.value}))}>{['supports','contradicts','context'].map(k=><NativeSelectOption key={k} value={k}>{t(resultLabel(k))}</NativeSelectOption>)}</NativeSelect></label>{registerError && <Alert variant="destructive" className="col-span-full">{t(errorMessageKey(registerError))}</Alert>}
        <div className="actions col-span-full">
         <DialogClose render={<Button size="sm" variant="outline" type="button" disabled={busy}/>}>{t("cancel")}</DialogClose>
         <Button size="sm" type="submit" disabled={busy}>{t("registerClaimForReview")}</Button>
        </div></form>
     </DialogContent>
    </Dialog>
   </div>{!snapshot.claims.length&&<p className="muted">{t("noClaimsToReview")}</p>}{snapshot.claims.map(c=><div className="measurement" key={c.id}><b>{c.statement}</b><p>{c.scope} · {t(resultLabel(c.status), {defaultValue:c.status})}</p><p>{c.limitations}</p>{c.evidence.map((e,i)=><p key={i}>{snapshot.sources.find(s=>s.id===e.source_id)?.title} · {e.location} · {t(resultLabel(e.relation), {defaultValue:e.relation})} · {e.note}</p>)}</div>)}{snapshot.claims.length>0&&<form onSubmit={e=>{e.preventDefault();void run(async()=>{setSnapshot(await api<Snapshot>(base+'/reviews',{expected:snapshot.snapshot_id,claim_id:claim,reviewer,rationale,decision}));setHits(null)})}}><label>{t("claim")}<NativeSelect className="w-full" required value={claim} onChange={e=>setClaim(e.target.value)}><NativeSelectOption value="">{t("selectAnOption")}</NativeSelectOption>{snapshot.claims.map(c=><NativeSelectOption key={c.id} value={c.id}>{c.statement}</NativeSelectOption>)}</NativeSelect></label><label>{t("reviewer")}<TextInput required value={reviewer} onChange={e=>setReviewer(e.target.value)}/></label><label>{t("rationale")}<TextInput required value={rationale} onChange={e=>setRationale(e.target.value)}/></label><label>{t("decision")}<NativeSelect className="w-full" value={decision} onChange={e=>setDecision(e.target.value)}><NativeSelectOption value="accepted">{t("accept")}</NativeSelectOption><NativeSelectOption value="rejected">{t("reject")}</NativeSelectOption><NativeSelectOption value="withdrawn">{t("withdraw")}</NativeSelectOption></NativeSelect></label><Button size="xs" variant="default" type="submit" disabled={busy||!claim}>{t("saveReview")}</Button></form>}<details><summary>{t("knowledgeSnapshot")}</summary><code className="hash">{snapshot.snapshot_id}</code><p>{t("theseRecordsHaveBeenReviewedLocally")}</p></details></section></>}</>;
}
