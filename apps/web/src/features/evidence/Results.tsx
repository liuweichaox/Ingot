import {useEffect,useRef} from 'react';
import * as echarts from 'echarts';

type Dict=Record<string,unknown>;
const obj=(v:unknown):Dict=>v&&typeof v==='object'&&!Array.isArray(v)?v as Dict:{};
const rows=(v:unknown):Dict[]=>Array.isArray(v)?v.map(obj):[];
const summaryColumns = [
 ["n", "有效数"], ["minimum", "最小值"], ["maximum", "最大值"],
 ["mean", "均值"], ["median", "中位数"], ["sample_sd", "样本标准差"],
] as const;
const fmt=(v:unknown)=>typeof v==='number'?Number(v.toPrecision(5)).toString():v==null?'—':String(v);
function MetricChart({train,test}:{train:Dict;test:Dict}){
 const ref=useRef<HTMLDivElement>(null);
 useEffect(()=>{if(!ref.current)return;const chart=echarts.init(ref.current);
 chart.setOption({tooltip:{trigger:'axis'},legend:{bottom:0},grid:{left:65,right:20,top:20,bottom:60},xAxis:{type:'category',data:['训练集','验证集']},yAxis:{type:'value',min:0},series:[{name:'模型 RMSE',type:'bar',data:[train.rmse,test.rmse]},{name:'训练均值基线 RMSE',type:'bar',data:[train.training_mean_baseline_rmse,test.training_mean_baseline_rmse]}]});
 const observer=new ResizeObserver(()=>chart.resize());observer.observe(ref.current);return()=>{observer.disconnect();chart.dispose()}},[train,test]);
 return <div className="chart" ref={ref} role="img" aria-label="训练集和验证集模型误差与基线对比"/>;
}
export function Results({method,report}:{method:string;report:Dict}){
 const body=obj(report.body),result=method==='profile'?report:obj(body.result),params=obj(body.parameters);
 const train=obj(result.training_metrics??result.training),test=obj(result.validation_metrics??result.validation);
 const hypotheses=rows(result.hypotheses),diagnostics=rows(result.training_diagnostics);
 const model=obj(result.model);
 const names=Array.isArray(params.features)?params.features:[params.feature];
 const coefficients=Array.isArray(model.coefficients)?model.coefficients:[model.slope];
 return <div className="scientific-results">
 {method==='profile'&&<>
  <h3>变量统计</h3>
  <div className="table-wrap">
   <table>
    <thead><tr><th scope="col">变量</th>{summaryColumns.map(([key, label]) => <th key={key} scope="col" className="numeric">{label}</th>)}</tr></thead>
    <tbody>{Object.entries(obj(result.summaries)).map(([name, summary]) => (
     <tr key={name}>
      <th scope="row">{name}</th>
      {summaryColumns.map(([key]) => <td key={key} className="numeric">{fmt(obj(summary)[key])}</td>)}
     </tr>
    ))}</tbody>
   </table>
  </div>
 </>}

 {(method==='regression'||method==='multivariate')&&<><h3>验证集表现</h3><div className="metrics">{[['RMSE',test.rmse],['MAE',test.mae],['有效观察数',test.n]].map(([label,value])=><div className="panel" key={String(label)}><small>{String(label)}</small><strong>{fmt(value)}</strong></div>)}</div><MetricChart train={train} test={test}/><p>验证集超出训练范围的观察数：{fmt(test.outside_training_range)}</p><h3>模型系数</h3><div className="table-wrap"><table><thead><tr><th>变量</th><th>系数（原始尺度）</th></tr></thead><tbody><tr><td>截距</td><td>{fmt(model.intercept)}</td></tr>{names.map((n,i)=><tr key={i}><td>{fmt(n)}</td><td>{fmt(coefficients[i])}</td></tr>)}</tbody></table></div>{diagnostics.length>0&&<><h3>训练集诊断</h3><div className="table-wrap"><table><thead><tr><th>变量</th><th>边际相关</th><th>偏相关</th><th>VIF</th></tr></thead><tbody>{diagnostics.map((d,i)=><tr key={i}><td>{fmt(d.feature)}</td><td>{fmt(d.marginal_r)}</td><td>{fmt(d.partial_r)}</td><td>{fmt(d.vif)}</td></tr>)}</tbody></table></div></>}</>}
 {method==='hypotheses'&&<><h3>竞争性假设评估</h3><div className="table-wrap"><table><thead><tr><th>假设标识</th><th>效应区域</th><th>综合结论</th></tr></thead><tbody>{hypotheses.map((h,i)=><tr key={i}><td>{fmt(h.id)}</td><td>{fmt(h.region)}</td><td>{fmt(h.outcome)}</td></tr>)}</tbody></table></div></>}
 {Array.isArray(result.limitations)&&<details><summary>科学解释限制</summary><ul>{result.limitations.map((v,i)=><li key={i}>{fmt(v)}</li>)}</ul></details>}
 <details><summary>完整科研证据与计算参数</summary><pre>{JSON.stringify(report,null,2)}</pre></details>
 </div>;
}
