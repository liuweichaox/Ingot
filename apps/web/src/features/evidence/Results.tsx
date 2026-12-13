import {Alert} from "../../components/ui/alert";
import {CorrelationHeatmap, DiagnosticDotPlot, ModelComparisonPlot} from "./EvidenceCharts";
import {HypothesisEvidence} from "./HypothesisEvidence";
import type {HypothesisRecord} from "../../types/research";
import {Card, CardContent, CardHeader, CardTitle} from "../../components/ui/card";
import {Table, TableBody, TableCell, TableHead, TableHeader, TableRow} from "../../components/ui/table";
import {limitationLabel} from "./limitation-labels";
import {useTranslation} from "react-i18next";
import {useEffect,useRef} from 'react';
import * as echarts from 'echarts';

type Dict=Record<string,unknown>;
const obj=(v:unknown):Dict=>v&&typeof v==='object'&&!Array.isArray(v)?v as Dict:{};
const rows=(v:unknown):Dict[]=>Array.isArray(v)?v.map(obj):[];
const summaryColumns = [
 ["n", "validCount"], ["minimum", "minimum"], ["maximum", "maximum"],
 ["mean", "mean"], ["median", "median"], ["sample_sd", "sampleStandardDeviation"],
] as const;
const fmt=(v:unknown)=>typeof v==='number'?Number(v.toPrecision(5)).toString():v==null?'—':String(v);
function MetricChart({train,test}:{train:Dict;test:Dict}){
 const {t} = useTranslation();
 const ref=useRef<HTMLDivElement>(null);
 useEffect(()=>{if(!ref.current)return;const chart=echarts.init(ref.current);
 chart.setOption({tooltip:{trigger:'axis'},legend:{bottom:0},grid:{left:65,right:20,top:20,bottom:60},xAxis:{type:'category',data:[t("trainingSet"),t("validationSet")]},yAxis:{type:'value',min:0},series:[{name:t("modelRmse"),type:'bar',data:[train.rmse,test.rmse]},{name:t("trainingMeanBaselineRmse"),type:'bar',data:[train.training_mean_baseline_rmse,test.training_mean_baseline_rmse]}]});
 const observer=new ResizeObserver(()=>chart.resize());observer.observe(ref.current);return()=>{observer.disconnect();chart.dispose()}},[train,test,t]);
 return <div className="chart" ref={ref} role="img" aria-label={t("modelErrorsAndBaselineForTheTrainingAndValidationSets")}/>;
}
export function Results({method,report}:{method:string;report:Dict}){
 const {t} = useTranslation();
 const body=obj(report.body),result=method==='profile'?report:obj(body.result),params=obj(body.parameters);
 const train=obj(result.training_metrics??result.training),test=obj(result.validation_metrics??result.validation);
 const rmse = test.rmse;
 const baselineRmse = test.training_mean_baseline_rmse;
 const comparison = typeof rmse === "number" && Number.isFinite(rmse)
  && typeof baselineRmse === "number" && Number.isFinite(baselineRmse)
  ? rmse < baselineRmse ? "validationBetterThanBaseline" : rmse > baselineRmse ? "validationWorseThanBaseline" : "validationMatchesBaseline"
  : null;
 const hypotheses = rows(result.hypotheses) as HypothesisRecord[];
 const diagnostics = rows(result.training_diagnostics);
 const model=obj(result.model);
 const names=Array.isArray(params.features)?params.features:[params.feature];
 const coefficients=Array.isArray(model.coefficients)?model.coefficients:[model.slope];
 return <div className="scientific-results">
 {method==='profile'&&<>
  <h3>{t("variableStatistics")}</h3>
  <Table>
   <TableHeader><TableRow><TableHead scope="col">{t("variables")}</TableHead>{summaryColumns.map(([key, label]) =>
    <TableHead key={key} scope="col" className="numeric">{t(label)}</TableHead>)}</TableRow></TableHeader>
   <TableBody>{Object.entries(obj(result.summaries)).map(([name, summary]) => (
    <TableRow key={name}>
     <TableHead scope="row">{name}</TableHead>
     {summaryColumns.map(([key]) => <TableCell key={key} className="numeric">{fmt(obj(summary)[key])}</TableCell>)}
    </TableRow>
   ))}</TableBody>
  </Table>
  <CorrelationHeatmap associations={rows(result.associations)}/>
 </>}

 {(method==='regression'||method==='multivariate')&&<><h3>{t("validationPerformance")}</h3>{comparison && <p>{t(comparison, {model: fmt(rmse), baseline: fmt(baselineRmse)})}</p>}
  {typeof test.outside_training_range === "number" && test.outside_training_range > 0 && (
    <Alert role="note">{t("extrapolationWarning", {outside: test.outside_training_range, total: test.n})}</Alert>
  )}
  <div className="metrics">{[['RMSE',test.rmse],['MAE',test.mae],[t("validObservations"),test.n]].map(([label,value])=><Card key={String(label)} size="sm"><CardHeader><CardTitle>{String(label)}</CardTitle></CardHeader><CardContent><strong>{fmt(value)}</strong></CardContent></Card>)}</div><MetricChart train={train} test={test}/>{method === "multivariate" && <ModelComparisonPlot validation={test} comparisons={rows(result.single_feature_comparisons)}/>}{test.outside_training_range === 0 && <p>{t("validationObservationsOutsideTheTrainingRange")} 0</p>}<h3>{t("modelCoefficients")}</h3><div className="table-wrap"><table><thead><tr><th>{t("variables")}</th><th>{t("coefficientOriginalScale")}</th></tr></thead><tbody><tr><td>{t("intercept")}</td><td>{fmt(model.intercept)}</td></tr>{names.map((n,i)=><tr key={i}><td>{fmt(n)}</td><td>{fmt(coefficients[i])}</td></tr>)}</tbody></table></div>{diagnostics.length>0&&<><h3>{t("trainingDiagnostics")}</h3><DiagnosticDotPlot diagnostics={diagnostics}/><div className="table-wrap"><table><thead><tr><th>{t("variables")}</th><th>{t("marginalCorrelation")}</th><th>{t("partialCorrelation")}</th><th>VIF</th></tr></thead><tbody>{diagnostics.map((d,i)=><tr key={i}><td>{fmt(d.feature)}</td><td>{fmt(d.marginal_r)}</td><td>{fmt(d.partial_r)}</td><td>{fmt(d.vif)}</td></tr>)}</tbody></table></div></>}</>}
 {method === "hypotheses" && <HypothesisEvidence records={hypotheses}/>}
 {Array.isArray(result.limitations) && (() => {
  const notes = (
   <ul className="report-interpretation-list">{result.limitations.map((value, index) => {
    const original = fmt(value);
    const key = limitationLabel(original);
    return <li key={index}>
     {method === "profile" && key?.startsWith("quality") && <strong>{t(key + "Title")}</strong>}
     <span>{key ? t(key) : original}</span>
    </li>;
   })}</ul>
  );
  return method === "profile" ? (
   <div className="report-interpretation">
    <h4>{t("scientificLimitations")}</h4>
    {notes}
   </div>
  ) : <details><summary>{t("scientificLimitations")}</summary>{notes}</details>;
 })()}
 <details><summary>{t("fullResearchEvidenceAndParameters")}</summary><pre>{JSON.stringify(report,null,2)}</pre></details>
 </div>;
}
