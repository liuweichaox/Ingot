import {Dialog, DialogClose, DialogContent, DialogHeader, DialogTitle, DialogTrigger} from "../../components/ui/dialog";
import {errorMessageKey} from "../../i18n/errors";
import {Eye, FileUp, ScanSearch, X} from "lucide-react";
import {Badge} from "../../components/ui/badge";
import {Card, CardAction, CardContent, CardHeader, CardTitle} from "../../components/ui/card";
import {useTranslation} from "react-i18next";
import { NativeSelect, NativeSelectOption } from "../../components/ui/native-select";
import { Alert } from "../../components/ui/alert";
import { Button } from "../../components/ui/button";
import { Input as TextInput } from "../../components/ui/input";
import { Textarea } from "../../components/ui/textarea";
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "../../components/ui/table";
import {useEffect, useRef, useState} from "react";
import type {WorkbenchState} from "../../types/workbench";
import {sourceLabel} from "../../types/labels";
import {api} from "../../services/api";
import type {Dataset,Evidence,Variable} from "../../types/research";

type ImportIssue = {record: number; variable: string; code: "missing" | "invalid_numeric" | "out_of_range"};
type ImportInspection = {row_count: number; issue_count: number; issues: ImportIssue[]};

type DatasetsProps = Pick<WorkbenchState, "selected" | "datasets" | "busy" | "path" | "run" | "refresh" | "openReport">;

export function Datasets({selected, datasets, busy, path, run, refresh, openReport}: DatasetsProps) {
 const {t, i18n} = useTranslation();
 const number = new Intl.NumberFormat(i18n.resolvedLanguage);
 const [name, setName] = useState("");
 const [csv, setCsv] = useState("");
 const [obs, setObs] = useState("id");
 const [source, setSource] = useState("user_supplied");
 const [variables, setVariables] = useState<Variable[]>([
  {name: "", unit: "1", role: "feature"},
  {name: "", unit: "1", role: "response"},
 ]);
 const [preview, setPreview] = useState<Dataset | null>(null);
 const [imported, setImported] = useState<Dataset | null>(null);
 const [importOpen, setImportOpen] = useState(false);
 const [importError, setImportError] = useState<Error | null>(null);
 const previewTitle = useRef<HTMLDivElement>(null);
 const previewTrigger = useRef<HTMLButtonElement>(null);
 useEffect(() => {
  if (preview) previewTitle.current?.focus();
 }, [preview]);
 const [inspection, setInspection] = useState<{input: string; report?: ImportInspection; error?: string} | null>(null);
 const importRequest = {name, csv_text: csv, observation_id: obs, source_kind: source, variables};
 const importInput = JSON.stringify(importRequest);
 const checked = inspection?.input === importInput ? inspection : null;
 const responseConfigured = variables.filter(variable => variable.role === "response").length === 1;
 const canInspect = !!(selected && csv && name.trim() && obs.trim() && responseConfigured
  && variables.every(variable => variable.name.trim() && variable.unit.trim()));
 const issueKey = {missing: "missing", invalid_numeric: "invalid", out_of_range: "outOfRange"};

 function inspectImport() {
  void run(async () => {
   try {
    setInspection({input: importInput, report: await api<ImportInspection>(path + "/datasets/inspect", importRequest)});
   } catch (cause) {
    setInspection({input: importInput, error: cause instanceof Error ? cause.message : String(cause)});
   }
  });
 }
 function openQualityReport(datasetId: string) {
  void run(async () => {
   const report = await api<Evidence>(path + "/datasets/" + datasetId + "/profile", {});
   await refresh(selected);
   setImported(null);
   openReport(report);
  });
 }

 return <><section><div className="section-head"><h2>{t("dataset")}</h2><Dialog open={importOpen} onOpenChange={open => {
      if (busy) return;
      setImportOpen(open);
      if (!open) { setCsv(""); setImportError(null); setInspection(null); }
    }}>
      <DialogTrigger render={<Button size="sm" type="button" disabled={!selected || busy}/>}>
        <FileUp aria-hidden="true"/>{t("importCsv")}
      </DialogTrigger>
      <DialogContent showCloseButton={false} className="sm:max-w-2xl max-h-[calc(100dvh-2rem)] overflow-y-auto">
        <DialogHeader><DialogTitle>{t("importIndustrialData")}</DialogTitle></DialogHeader>
        <form onSubmit={event => {
   event.preventDefault();
   if (!canInspect || busy || checked?.error) return;
   setImportError(null);
   void run(async () => {
    try {
     setImported(await api<Dataset>(path + "/datasets", importRequest));
    } catch (cause) {
     setImportError(cause instanceof Error ? cause : new Error(String(cause)));
     return;
    }
    setImportOpen(false);
    setCsv("");
    setName("");
    setInspection(null);
    await refresh(selected);
   });
  }}><div className="fields"><label>{t("datasetName")}<TextInput required value={name} onChange={e=>setName(e.target.value)}/></label><label>{t("source")}<NativeSelect className="w-full" value={source} onChange={e=>setSource(e.target.value)}><NativeSelectOption value="user_supplied">{t("userProvided")}</NativeSelectOption><NativeSelectOption value="synthetic">{t("syntheticData")}</NativeSelectOption></NativeSelect></label></div><label>{t("csvFile")}<input type="file" accept=".csv,text/csv" onChange={e=>{const f=e.target.files?.[0];setCsv('');if(f)void run(async()=>{setImportError(null);if(f.size>1000000){setImportError(new Error(t("theFileExceeds1Mb")));return;}try{setCsv(await f.text());setName(f.name)}catch(cause){setImportError(cause instanceof Error?cause:new Error(String(cause)))}})}}/></label><label>{t("observationIdColumn")}<TextInput required value={obs} onChange={e=>setObs(e.target.value)}/></label><h3>{t("variableDefinitions")}</h3>{variables.map((v,i)=><div className="variable" key={i}>{(['name','unit','role'] as const).map(k=><label key={k}>{({name:t("column"),unit:t("unit"),role:t("role")})[k]}{k==='role'?<NativeSelect className="w-full" value={v[k]} onChange={e=>setVariables(old=>old.map((x,j)=>j===i?{...x,role:e.target.value}:x))}><NativeSelectOption value="feature">{t("feature")}</NativeSelectOption><NativeSelectOption value="response">{t("response")}</NativeSelectOption></NativeSelect>:<TextInput required value={v[k]} onChange={e=>setVariables(old=>old.map((x,j)=>j===i?{...x,[k]:e.target.value}:x))}/>}</label>)}<Button size="xs" variant="ghost" type="button" className="quiet" disabled={variables.length<=2} onClick={()=>setVariables(old=>old.filter((_,j)=>j!==i))}>{t("remove")}</Button></div>)}<Button size="xs" variant="outline" type="button" className="secondary" disabled={variables.length>=30} onClick={()=>setVariables(old=>[...old,{name:'',unit:'1',role:'feature'}])}>{t("addVariable")}</Button>{csv && <details><summary>{t("rawDataPreview")}</summary>
   <Textarea readOnly aria-label={t("rawDataPreview")} value={csv.slice(0,3000)}/>
  </details>}
  {!responseConfigured && <p role="status">{t("oneResponseRequired")}</p>}
  {checked?.error && <Alert variant="destructive" role="alert">
   {t("csvInspectionFailed")}
   <p>{checked.error}</p>
  </Alert>}
  {checked?.report && <section aria-label={t("inspectCsv")}>
   <p role="status">{t("csvInspectionSummary", {rows: checked.report.row_count, issues: checked.report.issue_count})}</p>
   {checked.report.issues.length > 0 && <Table>
    <TableHeader><TableRow>
     <TableHead scope="col">{t("csvRecord")}</TableHead>
     <TableHead scope="col">{t("column")}</TableHead>
     <TableHead scope="col">{t("csvIssue")}</TableHead>
    </TableRow></TableHeader>
    <TableBody>{checked.report.issues.map(issue => (
     <TableRow key={issue.record + ":" + issue.variable}>
      <TableCell>{issue.record}</TableCell><TableCell>{issue.variable}</TableCell>
      <TableCell>{t(issueKey[issue.code])}</TableCell>
     </TableRow>
    ))}</TableBody>
   </Table>}
   {checked.report.issue_count > checked.report.issues.length && <p>{t("csvFirstIssues", {count: checked.report.issues.length})}</p>}
  </section>}
  {importError && <Alert variant="destructive">{importError.message === t("theFileExceeds1Mb")
   ? t("theFileExceeds1Mb") : t(errorMessageKey(importError))}</Alert>}
  <div className="actions">
   <DialogClose render={<Button size="sm" variant="ghost" type="button" disabled={busy}/>}>{t("cancel")}</DialogClose>
   <Button size="xs" variant="outline" type="button" disabled={!canInspect || busy} onClick={inspectImport}>{t("inspectCsv")}</Button>
   <Button size="sm" type="submit" disabled={!canInspect || busy || !!checked?.error}>{t("saveDataset")}</Button>
  </div></form>
      </DialogContent>
    </Dialog></div>
    {imported && <div className="dataset-import-result">
      <p role="status">{t("datasetImportComplete", {name: imported.name})}</p>
      <Button size="sm" type="button" disabled={busy} onClick={() => openQualityReport(imported.id)}>
        <ScanSearch aria-hidden="true"/>{t("dataQualityCheck")}
      </Button>
    </div>}
    {datasets.length ? (
    <div className="table-wrap">
      <Table>
        <TableHeader><TableRow>
          <TableHead scope="col">{t("name")}</TableHead><TableHead scope="col" className="numeric">{t("observations")}</TableHead>
          <TableHead scope="col" className="numeric">{t("variables")}</TableHead><TableHead scope="col">{t("source")}</TableHead><TableHead scope="col" className="numeric">{t("actions")}</TableHead>
        </TableRow></TableHeader>
        <TableBody>{datasets.map(dataset => (
          <TableRow key={dataset.id}>
            <TableHead scope="row">{dataset.name}</TableHead><TableCell className="numeric">{number.format(dataset.row_count)}</TableCell>
            <TableCell className="numeric">{number.format(dataset.variables.length)}</TableCell><TableCell><Badge variant="secondary">{t(sourceLabel(dataset.source_kind))}</Badge></TableCell>
            <TableCell><div className="table-actions">
              <Button size="xs" variant="ghost" type="button" disabled={busy} onClick={event => {
                previewTrigger.current = event.currentTarget;
                void run(async () => setPreview(await api<Dataset>(path + "/datasets/" + dataset.id)));
              }}><Eye aria-hidden="true"/>{t("preview")}</Button>
              <Button size="xs" variant="ghost" type="button" className="quiet" disabled={busy} onClick={() => openQualityReport(dataset.id)}><ScanSearch aria-hidden="true"/>{t("dataQualityCheck")}</Button>
            </div></TableCell>
          </TableRow>
        ))}</TableBody>
      </Table>
    </div>
  ) : <p className="empty">{selected ? t("noDatasetsYet") : t("selectAResearchProject")}</p>}</section>

 {preview && <Card size="sm" className="dataset-preview" aria-labelledby="dataset-preview-title">
  <CardHeader>
   <CardTitle role="heading" aria-level={2} id="dataset-preview-title" ref={previewTitle} tabIndex={-1}>{preview.name}</CardTitle>
   <CardAction>
    <Button size="icon-sm" variant="ghost" type="button" aria-label={t("close")} onClick={() => {
     setPreview(null);
     previewTrigger.current?.focus();
    }}><X aria-hidden="true"/></Button>
   </CardAction>
  </CardHeader>
  <CardContent className="dataset-preview-content">
   <div className="actions">
    <Badge variant="secondary">{t(sourceLabel(preview.source_kind))}</Badge>
    <span>{t("observationCount", {count: preview.row_count})}</span>
   </div>
   <Table>
    <TableHeader><TableRow>
     <TableHead scope="col">{t("column")}</TableHead>
     <TableHead scope="col">{t("role")}</TableHead>
     <TableHead scope="col">{t("unit")}</TableHead>
    </TableRow></TableHeader>
    <TableBody>
     <TableRow>
      <TableHead scope="row">{preview.observation_id}</TableHead>
      <TableCell><Badge variant="outline">{t("observationIdColumn")}</Badge></TableCell>
      <TableCell>—</TableCell>
     </TableRow>
     {preview.variables.map(variable => <TableRow key={variable.name}>
      <TableHead scope="row">{variable.name}</TableHead>
      <TableCell><Badge variant="outline">{t(variable.role === "response" ? "response" : "feature")}</Badge></TableCell>
      <TableCell>{variable.unit}</TableCell>
     </TableRow>)}
    </TableBody>
   </Table>
   <details>
    <summary>{t("rawDataPreview")}</summary>
    <pre>{preview.csv_text?.slice(0, 10000)}</pre>
    {preview.csv_text && preview.csv_text.length > 10000 && <p>{t("first10000CharactersOfTheRawCsv")}</p>}
   </details>
  </CardContent>
 </Card>}</>;
}
