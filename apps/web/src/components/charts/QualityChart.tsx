import {useEffect, useRef, useState} from "react";
import {useTranslation} from "react-i18next";
import {init, use} from "echarts/core";
import {BarChart} from "echarts/charts";
import {GridComponent, LegendComponent, TooltipComponent} from "echarts/components";
import {CanvasRenderer} from "echarts/renderers";
import {Button} from "../ui/button";
import {NativeSelect, NativeSelectOption} from "../ui/native-select";
import {Table, TableBody, TableCell, TableHead, TableHeader, TableRow} from "../ui/table";
import type {Evidence} from "../../types/research";

use([BarChart, GridComponent, LegendComponent, TooltipComponent, CanvasRenderer]);

const qualityStates = [
  ["usable", "valid", "#146d67"],
  ["missing", "missing", "#597f9b"],
  ["invalid_numeric", "invalid", "#c27344"],
  ["out_of_range", "outOfRange", "#a34f59"],
] as const;

type QualityState = typeof qualityStates[number][0];
type QualityIssue = {record: number; variable: string; code: QualityState};

export function QualityChart({report}: {report: Evidence}) {
  const {t} = useTranslation();
  const ref = useRef<HTMLDivElement>(null);
  const issueDetails = useRef<HTMLDetailsElement>(null);
  const [onlyIssues, setOnlyIssues] = useState(false);
  const [variable, setVariable] = useState("");
  const quality = report.report.quality as Record<string, Record<QualityState, number>> | undefined;
  const issues = report.report.issues as QualityIssue[] | undefined;
  const filtered = issues?.filter(issue => !variable || issue.variable === variable) ?? [];
  const issueListLimit = 25;

  useEffect(() => {
    if (!ref.current || !quality) return;
    const chart = init(ref.current);
    const names = Object.keys(quality);
    const states = onlyIssues ? qualityStates.slice(1) : qualityStates;
    chart.setOption({
      xAxis: {type: "value", minInterval: 1},
      yAxis: {type: "category", data: names, inverse: true, axisLabel: {width: 94, overflow: "truncate"}},
      tooltip: {trigger: "axis", renderMode: "richText"},
      legend: {bottom: 0},
      grid: {left: 110, right: 18, top: 12, bottom: 70},
      series: states.map(([key, label, color]) => ({
        name: t(label), type: "bar", stack: "quality", itemStyle: {color},
        data: names.map(name => quality[name][key]),
      })),
    });
    const observer = new ResizeObserver(() => chart.resize());
    observer.observe(ref.current);
    chart.on("click", ({name}) => {
      if (!names.includes(name)) return;
      setVariable(name);
      if (issueDetails.current) issueDetails.current.open = true;
    });
    return () => { observer.disconnect(); chart.dispose(); };
  }, [onlyIssues, quality, t]);

  if (!quality || !Object.keys(quality).length) return null;
  return (
    <div className="quality-evidence">
      <div className="section-head">
        <h4>{t("qualityByVariable")}</h4>
        <Button size="sm" variant="outline" type="button" aria-pressed={onlyIssues} onClick={() => setOnlyIssues(value => !value)}>
          {t("showOnlyQualityIssues")}
        </Button>
      </div>
      <div ref={ref} className="chart" role="img" aria-label={t("qualityByVariable")}
        style={{height: Math.max(220, Object.keys(quality).length * 24 + 86)}}/>
      {issues && <details ref={issueDetails}>
        <summary>{t("qualityIssueRecords")}</summary>
        <div className="quality-issue-details">
          <label>{t("variables")}
            <NativeSelect size="sm" value={variable} onChange={event => setVariable(event.target.value)}>
              <NativeSelectOption value="">{t("allQualityVariables")}</NativeSelectOption>
              {Object.keys(quality).map(name => <NativeSelectOption key={name} value={name}>{name}</NativeSelectOption>)}
            </NativeSelect>
          </label>
          <p role="status">{t("qualityIssueCount", {count: filtered.length})}</p>
          {filtered.length > 0 && <Table>
            <TableHeader><TableRow>
              <TableHead scope="col">{t("csvRecord")}</TableHead>
              <TableHead scope="col">{t("variables")}</TableHead>
              <TableHead scope="col">{t("csvIssue")}</TableHead>
            </TableRow></TableHeader>
            <TableBody>{filtered.slice(0, issueListLimit).map(issue => (
              <TableRow key={issue.record + ":" + issue.variable}>
                <TableCell>{issue.record}</TableCell>
                <TableCell>{issue.variable}</TableCell>
                <TableCell>{t(qualityStates.find(([code]) => code === issue.code)?.[1] ?? issue.code)}</TableCell>
              </TableRow>
            ))}</TableBody>
          </Table>}
          {filtered.length > issueListLimit && <p>{t("csvFirstIssues", {count: issueListLimit})}</p>}
        </div>
      </details>}
    </div>
  );
}
