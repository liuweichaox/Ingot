export type Project={id:string;title:string;question:string;status:string};
export type Variable={name:string;unit:string;role:string};
export type Dataset={id:string;name:string;row_count:number;source_kind:string;schema_sha256:string;variables:Variable[];observation_id:string;csv_text?:string};
export type Evidence={project_id:string;proposal_id?:string;id:string;method:string;source_kind:string;created_at:string;dataset_ids?:string[];partition_columns_checked?:string[];report:Record<string,unknown>};
export type Verification={report_integrity:boolean;dataset_integrity:boolean;replay_verified:boolean|null;scientific_validity_verified:boolean};
