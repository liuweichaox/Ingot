import {useEffect,useState} from "react";
import type {Project,Variable,Dataset,Evidence,Verification} from "../types/research";
import {api} from "../services/api";

export function useWorkbench(){
 const [projects,setProjects]=useState<Project[]>([]),[selected,setSelected]=useState(''),[tab,setTab]=useState('overview');
 const [datasets,setDatasets]=useState<Dataset[]>([]),[reports,setReports]=useState<Evidence[]>([]),[active,setActive]=useState<Evidence|null>(null),[verified,setVerified]=useState<Verification|null>(null);
 const [title,setTitle]=useState(''),[question,setQuestion]=useState(''),[name,setName]=useState(''),[csv,setCsv]=useState(''),[obs,setObs]=useState('id'),[source,setSource]=useState('user_supplied');
 const [variables,setVariables]=useState<Variable[]>([{name:'',unit:'1',role:'feature'},{name:'',unit:'1',role:'response'}]);
 const [training,setTraining]=useState(''),[validation,setValidation]=useState(''),[method,setMethod]=useState('regression'),[features,setFeatures]=useState<string[]>([]),[threshold,setThreshold]=useState(.3);
 const [preview,setPreview]=useState<Dataset|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState(''),[assistant,setAssistant]=useState(false),[importOpen,setImportOpen]=useState(false);
 const current=projects.find(p=>p.id===selected),train=datasets.find(d=>d.id===training);
 const path='projects/'+selected;
 async function run(fn:()=>Promise<void>){setBusy(true);setError('');try{await fn()}catch(e){setError(e instanceof Error?e.message:String(e))}finally{setBusy(false)}}
 async function refresh(key:string){const [p,d,r]=await Promise.all([api<Project[]>('projects'),api<Dataset[]>('projects/'+key+'/datasets'),api<Evidence[]>('projects/'+key+'/reports')]);setProjects(p);setDatasets(d);setReports(r)}
 useEffect(()=>{void run(async()=>{const p=await api<Project[]>('projects');setProjects(p);if(p.length){setSelected(p[0].id);await refresh(p[0].id)}})},[]);
 function choose(key:string){setSelected(key);setDatasets([]);setReports([]);setActive(null);setVerified(null);setPreview(null);setTraining('');setValidation('');setFeatures([]);setCsv('');setName('');setImportOpen(false);if(key)void run(()=>refresh(key))}
 function navigate(key:string){setTab(key);setActive(null);setVerified(null);if(key==='discovery')setMethod('hypotheses');if(key==='model')setMethod('regression')}
 function openReport(r:Evidence){setActive(r);setVerified(null);setTab('reports')}
 function exportReport(r:Evidence){const url=URL.createObjectURL(new Blob([JSON.stringify(r,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='ingot-'+r.id+'.json';a.click();URL.revokeObjectURL(url)}
 return {projects,selected,setSelected,tab,setTab,datasets,reports,active,setActive,verified,setVerified,title,setTitle,question,setQuestion,name,setName,csv,setCsv,obs,setObs,source,setSource,variables,setVariables,training,setTraining,validation,setValidation,method,setMethod,features,setFeatures,threshold,setThreshold,preview,setPreview,busy,error,assistant,setAssistant,importOpen,setImportOpen,current,train,path,run,refresh,choose,navigate,openReport,exportReport};
}
