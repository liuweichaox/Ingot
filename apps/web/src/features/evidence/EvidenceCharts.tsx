import {useEffect, useMemo, useRef, useState} from "react";
import {useTranslation} from "react-i18next";
import * as echarts from "echarts";
import {NativeSelect, NativeSelectOption} from "../../components/ui/native-select";
import {Table, TableBody, TableCell, TableHead, TableHeader, TableRow} from "../../components/ui/table";
import type {HypothesisRecord} from "../../types/research";

type Row = Record<string, unknown>;
const finite = (value: unknown): value is number => typeof value === "number" && Number.isFinite(value);
const signedAxis = {type: "value", min: -1, max: 1} as const;

function EvidenceChart({option, label, height}: {option: echarts.EChartsOption; label: string; height?: number}) {
  const element = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!element.current) return;
    const chart = echarts.init(element.current);
    chart.setOption(option);
    const observer = new ResizeObserver(() => chart.resize());
    observer.observe(element.current);
    return () => { observer.disconnect(); chart.dispose(); };
  }, [option]);
  return <div ref={element} className="chart" style={{height}} role="img" aria-label={label}/>;
}

export function CorrelationHeatmap({associations}: {associations: Row[]}) {
  const {t} = useTranslation();
  const title = t("pairwiseCorrelationHeatmap");
  const option = useMemo<echarts.EChartsOption | null>(() => {
    const observations = associations.filter(row => typeof row.x === "string" && typeof row.y === "string" && finite(row.r));
    if (!observations.length) return null;
    const names = [...new Set(observations.flatMap(row => [String(row.x), String(row.y)]))];
    const index = new Map(names.map((name, position) => [name, position]));
    const cells = observations.flatMap(row => {
      const x = index.get(String(row.x))!;
      const y = index.get(String(row.y))!;
      return [[x, y, row.r as number, finite(row.n) ? row.n : null], [y, x, row.r as number, finite(row.n) ? row.n : null]];
    });
    return {
      grid: {left: 100, right: 12, top: 12, bottom: 100},
      tooltip: {renderMode: "richText", formatter: item => {
        const value = (Array.isArray(item) ? item[0]?.value : item.value) as number[] | undefined;
        return value ? `${names[value[0]]} · ${names[value[1]]}\nr = ${value[2].toFixed(3)}${finite(value[3]) ? "\nn = " + value[3] : ""}` : "";
      }},
      xAxis: {type: "category", data: names, axisLabel: {rotate: 30, width: 88, overflow: "truncate"}},
      yAxis: {type: "category", data: names, inverse: true, axisLabel: {width: 78, overflow: "truncate"}},
      visualMap: {dimension: 2, min: -1, max: 1, orient: "horizontal", left: "center", bottom: 0,
        inRange: {color: ["#2166ac", "#f7f7f7", "#b2182b"]}},
      series: [{type: "heatmap", data: cells}],
    };
  }, [associations]);

  if (!option) return null;
  return <><h3>{title}</h3><EvidenceChart option={option} label={title}/></>;
}

export function DiagnosticDotPlot({diagnostics}: {diagnostics: Row[]}) {
  const {t} = useTranslation();
  const title = t("correlationComparison");
  const option = useMemo<echarts.EChartsOption | null>(() => {
    const valid = diagnostics.filter(row => typeof row.feature === "string" && (finite(row.marginal_r) || finite(row.partial_r)));
    if (!valid.length) return null;
    const series = [
      {key: "marginal_r", label: t("marginalCorrelation"), symbol: "circle", offset: -5},
      {key: "partial_r", label: t("partialCorrelation"), symbol: "diamond", offset: 5},
    ];
    return {
      color: ["#2166ac", "#b35806"],
      grid: {left: 105, top: 12, right: 16, bottom: 62},
      tooltip: {trigger: "item", renderMode: "richText"},
      legend: {bottom: 0},
      xAxis: {...signedAxis, name: "r", nameLocation: "middle", nameGap: 22},
      yAxis: {type: "category", data: valid.map(row => String(row.feature)), inverse: true,
        axisLabel: {width: 82, overflow: "truncate"}},
      series: series.map(({key, label, symbol, offset}) => ({
        type: "scatter", name: label, symbol, symbolSize: 9, symbolOffset: [0, offset],
        data: valid.flatMap(row => finite(row[key]) ? [[row[key], String(row.feature)]] : []),
      })),
    };
  }, [diagnostics, t]);

  if (!option) return null;
  return <><h4>{title}</h4><EvidenceChart option={option} label={title} height={Math.max(210, diagnostics.length * 24 + 80)}/></>;
}

export function HypothesisIntervalPlot({records}: {records: HypothesisRecord[]}) {
  const {t} = useTranslation();
  const [selected, setSelected] = useState("");
  const features = [...new Set(records.flatMap(record => record.hypothesis?.feature ? [record.hypothesis.feature] : []))];
  const feature = features.includes(selected) ? selected : features[0];
  // A feature's stage estimates are shared by its competing hypotheses.
  const record = records.find(item => item.hypothesis?.feature === feature);
  const option = useMemo<echarts.EChartsOption | null>(() => {
    const stageNames = [t("explorationDataset"), t("validationSet")];
    const intervals = (record?.evidence ?? []).flatMap(stage => {
      const row = stage.stage === "exploration" ? 0 : stage.stage === "validation" ? 1 : -1;
      const interval = stage.estimate?.interval;
      return row >= 0 && interval?.length === 2 && interval.every(finite) ? [[row, interval[0], interval[1]]] : [];
    });
    const points = (record?.evidence ?? []).flatMap(stage => {
      const row = stage.stage === "exploration" ? 0 : stage.stage === "validation" ? 1 : -1;
      const estimate = stage.estimate?.r;
      return row >= 0 && finite(estimate) ? [[estimate, row]] : [];
    });
    if (!intervals.length && !points.length) return null;
    return {
      grid: {left: 114, right: 22, top: 10, bottom: 38},
      xAxis: {...signedAxis, name: "r", nameLocation: "middle", nameGap: 20},
      yAxis: {type: "category", data: stageNames, inverse: true, axisLabel: {width: 95, overflow: "truncate"}},
      series: [
        {
          type: "custom", data: intervals, encode: {x: [1, 2], y: 0},
          renderItem: (_, api) => {
            const low = api.coord([api.value(1), api.value(0)]);
            const high = api.coord([api.value(2), api.value(0)]);
            const stroke = {stroke: "#2166ac", lineWidth: 2};
            return {type: "group", children: [
              {type: "line", shape: {x1: low[0], y1: low[1], x2: high[0], y2: high[1]}, style: stroke},
              ...[low, high].map(point => ({type: "line" as const,
                shape: {x1: point[0], y1: point[1] - 5, x2: point[0], y2: point[1] + 5}, style: stroke})),
            ]};
          },
        },
        {type: "scatter", data: points, symbolSize: 9, itemStyle: {color: "#2166ac"}},
      ],
    };
  }, [record, t]);

  if (!feature) return null;
  const title = t("associationIntervalPlot");
  return <>
    <div className="section-head">
      <h3>{title}</h3>
      {features.length > 1 && <NativeSelect size="sm" aria-label={t("features")}
        value={feature} onChange={event => setSelected(event.target.value)}>
        {features.map(name => <NativeSelectOption key={name} value={name}>{name}</NativeSelectOption>)}
      </NativeSelect>}
    </div>
    {option ? <EvidenceChart option={option} label={title + " · " + feature} height={164}/> : <p>{t("noAssociationInterval")}</p>}
  </>;
}

export function ModelComparisonPlot({validation, comparisons}: {validation: Row; comparisons: Row[]}) {
  const {t} = useTranslation();
  const title = t("singleFeatureModelComparison");
  const complete = validation.rmse;
  const baseline = validation.training_mean_baseline_rmse;
  const points = comparisons.flatMap(({feature, validation: result}) => {
    const rmse = (result as Row | undefined)?.rmse;
    return typeof feature === "string" && finite(rmse) ? [{feature, rmse}] : [];
  });
  if (!finite(complete) || !finite(baseline) || !points.length) return null;

  const labels = [t("fullMultivariateModel"), t("trainingMeanBaseline"), ...points.map(point => point.feature)];
  const values = [complete, baseline, ...points.map(point => point.rmse)];
  const option: echarts.EChartsOption = {
    grid: {left: 100, top: 12, right: 22, bottom: 52},
    xAxis: {type: "value", min: 0, name: "RMSE", nameLocation: "middle", nameGap: 24,
      max: ({max}) => Math.min(Number.MAX_VALUE, max * 1.06 || 1)},
    yAxis: {
      type: "category", inverse: true,
      data: labels.map((_, index) => String(index)),
      axisLabel: {width: 80, overflow: "truncate", formatter: index => labels[Number(index)]},
    },
    tooltip: {renderMode: "richText", formatter: item => {
      const point = Array.isArray(item) ? item[0] : item;
      const values = point.value as [number, number];
      return `${point.name}\nRMSE = ${Number(values[0].toPrecision(5))}`;
    }},
    series: [{
      type: "scatter", symbolSize: 10,
      data: [
        {name: t("fullMultivariateModel"), value: [complete, 0], symbol: "diamond", itemStyle: {color: "#2166ac"}},
        {name: t("trainingMeanBaseline"), value: [baseline, 1], symbol: "rect", itemStyle: {color: "#9c570e"}},
        ...points.map(({feature, rmse}, index) => ({name: feature, value: [rmse, index + 2], itemStyle: {color: "#487c62"}})),
      ],
    }],
  };
  return (
    <>
      <h4>{title}</h4>
      <EvidenceChart option={option} label={title} height={Math.max(200, 24 * (points.length + 2) + 64)}/>
      <p>{t("sameValidationRowsModelComparison")}</p>
      <details>
        <summary>{t("modelComparisonValues")}</summary>
        <Table>
          <TableHeader><TableRow>
            <TableHead scope="col">{t("modelComparisonModel")}</TableHead>
            <TableHead scope="col" className="numeric">RMSE</TableHead>
          </TableRow></TableHeader>
          <TableBody>{labels.map((label, index) => (
            <TableRow key={index}>
              <TableHead scope="row">{label}</TableHead>
              <TableCell className="numeric">{Number(values[index].toPrecision(5))}</TableCell>
            </TableRow>
          ))}</TableBody>
        </Table>
      </details>
    </>
  );
}
