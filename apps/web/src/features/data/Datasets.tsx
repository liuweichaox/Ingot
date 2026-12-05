import {useTranslation} from "react-i18next";
import { NativeSelect, NativeSelectOption } from "../../components/ui/native-select";
import { Alert } from "../../components/ui/alert";
import { Button } from "../../components/ui/button";
import { Input as TextInput } from "../../components/ui/input";
import { Textarea } from "../../components/ui/textarea";
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "../../components/ui/table";
import {useState} from "react";
import type {WorkbenchState} from "../../types/workbench";
import {sourceLabel} from "../../types/labels";
import {api} from "../../services/api";
import type {Dataset,Evidence,Variable} from "../../types/research";

type ImportIssue = {record: number; variable: string; code: "missing" | "invalid_numeric" | "out_of_range"};
type ImportInspection = {row_count: number; issue_count: number; issues: ImportIssue[]};

type DatasetsProps = Pick<WorkbenchState, "selected" | "datasets" | "busy" | "path" | "run" | "refresh" | "openReport">;

export function Datasets({selected, datasets, busy, path, run, refresh, openReport}: DatasetsProps) {
 const {t} = useTranslation();
 const [name, setName] = useState("");
 const [csv, setCsv] = useState("");
 const [obs, setObs] = useState("id");
 const [source, setSource] = useState("user_supplied");
 const [variables, setVariables] = useState<Variable[]>([
  {name: "", unit: "1", role: "feature"},
  {name: "", unit: "1", role: "response"},
 ]);
 const [preview, setPreview] = useState<Dataset | null>(null);
 const [importOpen, setImportOpen] = useState(false);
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
 return <><section><div className="section-head"><h2>{t("dataset")}</h2><Button size="xs" variant="default" type="button" disabled={!selected||busy} onClick={()=>setImportOpen(!importOpen)} aria-expanded={importOpen}>{importOpen ? t("hideImportForm") : t("importCsv")}</Button></div>{datasets.length ? (
    <div className="table-wrap">
      <Table>
        <TableHeader><TableRow>
          <TableHead scope="col">{t("name")}</TableHead><TableHead scope="col" className="numeric">{t("observations")}</TableHead>
          <TableHead scope="col" className="numeric">{t("variables")}</TableHead><TableHead scope="col">{t("source")}</TableHead><TableHead scope="col" className="numeric">{t("actions")}</TableHead>
        </TableRow></TableHeader>
        <TableBody>{datasets.map(dataset => (
          <TableRow key={dataset.id}>
            <TableHead scope="row">{dataset.name}</TableHead><TableCell className="numeric">{dataset.row_count}</TableCell>
            <TableCell className="numeric">{dataset.variables.length}</TableCell><TableCell>{t(sourceLabel(dataset.source_kind))}</TableCell>
            <TableCell><div className="table-actions">
              <Button size="xs" variant="ghost" type="button" className="quiet" disabled={busy} onClick={() => void run(async () => {
                setPreview(await api<Dataset>(path + "/datasets/" + dataset.id));
              })}>{t("preview")}</Button>
              <Button size="xs" variant="ghost" type="button" className="quiet" disabled={busy} onClick={() => void run(async () => {
                const report = await api<Evidence>(path + "/datasets/" + dataset.id + "/profile", {});
                await refresh(selected);
                openReport(report);
              })}>{t("dataQualityCheck")}</Button>
            </div></TableCell>
          </TableRow>
        ))}</TableBody>
      </Table>
    </div>
  ) : <p className="empty">{selected ? t("noDatasetsYet") : t("selectAResearchProject")}</p>}</section>
 {importOpen&&<section className="form-surface"><h2>{t("importIndustrialData")}</h2><form onSubmit={e=>{e.preventDefault();void run(async()=>{await api(path+'/datasets',importRequest);await refresh(selected);setImportOpen(false);setCsv('');setName('');setInspection(null)})}}><div className="fields"><label>{t("datasetName")}<TextInput required value={name} onChange={e=>setName(e.target.value)}/></label><label>{t("source")}<NativeSelect className="w-full" value={source} onChange={e=>setSource(e.target.value)}><NativeSelectOption value="user_supplied">{t("userProvided")}</NativeSelectOption><NativeSelectOption value="synthetic">{t("syntheticData")}</NativeSelectOption></NativeSelect></label></div><label>{t("csvFile")}<input type="file" accept=".csv,text/csv" onChange={e=>{const f=e.target.files?.[0];setCsv('');if(f)void run(async()=>{if(f.size>1000000)throw Error(t("theFileExceeds1Mb"));setCsv(await f.text());setName(f.name)})}}/></label><label>{t("observationIdColumn")}<TextInput required value={obs} onChange={e=>setObs(e.target.value)}/></label><h3>{t("variableDefinitions")}</h3>{variables.map((v,i)=><div className="variable" key={i}>{(['name','unit','role'] as const).map(k=><label key={k}>{({name:t("column"),unit:t("unit"),role:t("role")})[k]}{k==='role'?<NativeSelect className="w-full" value={v[k]} onChange={e=>setVariables(old=>old.map((x,j)=>j===i?{...x,role:e.target.value}:x))}><NativeSelectOption value="feature">{t("feature")}</NativeSelectOption><NativeSelectOption value="response">{t("response")}</NativeSelectOption></NativeSelect>:<TextInput required value={v[k]} onChange={e=>setVariables(old=>old.map((x,j)=>j===i?{...x,[k]:e.target.value}:x))}/>}</label>)}<Button size="xs" variant="ghost" type="button" className="quiet" disabled={variables.length<=2} onClick={()=>setVariables(old=>old.filter((_,j)=>j!==i))}>{t("remove")}</Button></div>)}<Button size="xs" variant="outline" type="button" className="secondary" disabled={variables.length>=30} onClick={()=>setVariables(old=>[...old,{name:'',unit:'1',role:'feature'}])}>{t("addVariable")}</Button>{csv && <details><summary>{t("rawDataPreview")}</summary>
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
  <div className="actions">
   <Button size="xs" variant="outline" type="button" disabled={!canInspect || busy} onClick={inspectImport}>{t("inspectCsv")}</Button>
   <Button size="sm" type="submit" disabled={!canInspect || busy || !!checked?.error}>{t("saveDataset")}</Button>
  </div></form></section>}
 {preview&&<section><div className="section-head"><h2>{preview.name}</h2><Button size="xs" variant="ghost" type="button" className="quiet" onClick={()=>setPreview(null)}>{t("close")}</Button></div><p>{t("observationCount", {count: preview.row_count})} · {t(sourceLabel(preview.source_kind))}</p><pre>{preview.csv_text?.slice(0,10000)}</pre><small>{t("first10000CharactersOfTheRawCsv")}</small></section>}</>;
}
