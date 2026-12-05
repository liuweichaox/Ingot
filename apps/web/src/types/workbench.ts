import type {Dispatch,SetStateAction} from "react";
import type {Project,Dataset,Evidence,Verification} from "./research";
export interface WorkbenchState {
 projects: Project[];
 selected: string;
 tab: string;
 datasets: Dataset[];
 reports: Evidence[];
 active: Evidence|null;
 verified: Verification|null;
 busy: boolean;
 error: string;
 assistant: boolean;
 current: Project|undefined;
 path: string;
 run: (fn:()=>Promise<void>)=>Promise<void>;
 refresh: (key:string)=>Promise<void>;
 choose: (key:string)=>void;
 openNewProject: (key:string)=>Promise<void>;
 navigate: (key:string)=>void;
 openReport: (r:Evidence)=>void;
 exportReport: (r:Evidence)=>void;
 setVerified: Dispatch<SetStateAction<Verification|null>>;
 setAssistant: Dispatch<SetStateAction<boolean>>;
}
