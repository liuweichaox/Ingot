import { NativeSelect, NativeSelectOption } from "../../components/ui/native-select";
import { Button } from "../../components/ui/button";
import { Input as TextInput } from "../../components/ui/input";
import { Textarea } from "../../components/ui/textarea";
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from "../../components/ui/table";
import {useState} from "react";
import type {WorkbenchState} from "../../types/workbench";
import {sourceLabel} from "../../types/labels";
import {api} from "../../services/api";
import type {Dataset,Evidence,Variable} from "../../types/research";

type DatasetsProps = Pick<WorkbenchState, "selected" | "datasets" | "busy" | "path" | "run" | "refresh" | "openReport">;

export function Datasets({selected, datasets, busy, path, run, refresh, openReport}: DatasetsProps) {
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
 return <><section><div className="section-head"><h2>数据集</h2><Button size="xs" variant="default" type="button" disabled={!selected||busy} onClick={()=>setImportOpen(!importOpen)} aria-expanded={importOpen}>{importOpen ? "收起导入表单" : "导入 CSV"}</Button></div>{datasets.length ? (
    <div className="table-wrap">
      <Table>
        <TableHeader><TableRow>
          <TableHead scope="col">名称</TableHead><TableHead scope="col" className="numeric">观察数</TableHead>
          <TableHead scope="col" className="numeric">变量</TableHead><TableHead scope="col">来源</TableHead><TableHead scope="col" className="numeric">操作</TableHead>
        </TableRow></TableHeader>
        <TableBody>{datasets.map(dataset => (
          <TableRow key={dataset.id}>
            <TableHead scope="row">{dataset.name}</TableHead><TableCell className="numeric">{dataset.row_count}</TableCell>
            <TableCell className="numeric">{dataset.variables.length}</TableCell><TableCell>{sourceLabel(dataset.source_kind)}</TableCell>
            <TableCell><div className="table-actions">
              <Button size="xs" variant="ghost" type="button" className="quiet" disabled={busy} onClick={() => void run(async () => {
                setPreview(await api<Dataset>(path + "/datasets/" + dataset.id));
              })}>预览</Button>
              <Button size="xs" variant="ghost" type="button" className="quiet" disabled={busy} onClick={() => void run(async () => {
                const report = await api<Evidence>(path + "/datasets/" + dataset.id + "/profile", {});
                await refresh(selected);
                openReport(report);
              })}>质量分析</Button>
            </div></TableCell>
          </TableRow>
        ))}</TableBody>
      </Table>
    </div>
  ) : <p className="empty">{selected ? "尚无数据集" : "请选择研究项目"}</p>}</section>
 {importOpen&&<section className="form-surface"><h2>导入工业数据</h2><form onSubmit={e=>{e.preventDefault();void run(async()=>{await api(path+'/datasets',{name,csv_text:csv,observation_id:obs,source_kind:source,variables});await refresh(selected);setImportOpen(false);setCsv('');setName('')})}}><div className="fields"><label>数据集名称<TextInput required value={name} onChange={e=>setName(e.target.value)}/></label><label>来源<NativeSelect className="w-full" value={source} onChange={e=>setSource(e.target.value)}><NativeSelectOption value="user_supplied">用户提供</NativeSelectOption><NativeSelectOption value="synthetic">合成数据</NativeSelectOption></NativeSelect></label></div><label>CSV 文件<input type="file" accept=".csv,text/csv" onChange={e=>{const f=e.target.files?.[0];setCsv('');if(f)void run(async()=>{if(f.size>1000000)throw Error('文件超过 1 MB');setCsv(await f.text());setName(f.name)})}}/></label><label>观察 ID 列<TextInput required value={obs} onChange={e=>setObs(e.target.value)}/></label><h3>变量定义</h3>{variables.map((v,i)=><div className="variable" key={i}>{(['name','unit','role'] as const).map(k=><label key={k}>{({name:'列名',unit:'单位',role:'角色'})[k]}{k==='role'?<NativeSelect className="w-full" value={v[k]} onChange={e=>setVariables(old=>old.map((x,j)=>j===i?{...x,role:e.target.value}:x))}><NativeSelectOption value="feature">特征</NativeSelectOption><NativeSelectOption value="response">响应</NativeSelectOption></NativeSelect>:<TextInput required value={v[k]} onChange={e=>setVariables(old=>old.map((x,j)=>j===i?{...x,[k]:e.target.value}:x))}/>}</label>)}<Button size="xs" variant="ghost" type="button" className="quiet" disabled={variables.length<=2} onClick={()=>setVariables(old=>old.filter((_,j)=>j!==i))}>移除</Button></div>)}<Button size="xs" variant="outline" type="button" className="secondary" disabled={variables.length>=30} onClick={()=>setVariables(old=>[...old,{name:'',unit:'1',role:'feature'}])}>添加变量</Button><label>原始数据预览<Textarea readOnly value={csv.slice(0,3000)}/></label><Button size="xs" variant="default" type="submit" disabled={busy||!selected||!csv||variables.filter(v=>v.role==='response').length!==1}>保存数据集</Button></form></section>}
 {preview&&<section><div className="section-head"><h2>{preview.name}</h2><Button size="xs" variant="ghost" type="button" className="quiet" onClick={()=>setPreview(null)}>关闭</Button></div><p>{preview.row_count} 条观察 · {sourceLabel(preview.source_kind)}</p><pre>{preview.csv_text?.slice(0,10000)}</pre><small>原始 CSV 前 10,000 字符</small></section>}</>;
}
