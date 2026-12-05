import {ArrowUpRight, Database, FileText} from "lucide-react";
import { Card, CardAction, CardContent, CardHeader, CardTitle } from "../../components/ui/card";
import { Button } from "../../components/ui/button";
import type {WorkbenchState} from "../../types/workbench";
import {sourceLabel} from "../../types/labels";
import {ReportTable} from "../evidence/ReportTable";

type OverviewProps = Pick<WorkbenchState, "current" | "datasets" | "reports" | "navigate" | "openReport">;

export function Overview({current, datasets, reports, navigate, openReport}: OverviewProps) {
  if (!current) {
    return (
      <section className="project-brief">
        <h2>选择研究项目</h2>

        <Button size="xs" variant="default" type="button" onClick={() => navigate("projects")}>打开项目列表</Button>
      </section>
    );
  }

  return (
    <div className="project-overview">
      <section className="project-brief" aria-labelledby="project-title">
        <div className="project-summary">
          <h2 id="project-title">{current.title}</h2>
          <p>{current.question}</p>
        </div>
        <dl className="project-index">
          <div><dt><Database aria-hidden="true" size={14}/>已导入数据集</dt><dd>{datasets.length}</dd></div>
          <div><dt><FileText aria-hidden="true" size={14}/>项目报告</dt><dd>{reports.length}</dd></div>
        </dl>
      </section>

      <div className="overview-columns">
        <Card>
          <CardHeader>
            <CardTitle role="heading" aria-level={2}>最近报告</CardTitle>
            <CardAction>
              <Button size="xs" variant="ghost" type="button" onClick={() => navigate("reports")}>
                全部报告 <ArrowUpRight aria-hidden="true"/>
              </Button>
            </CardAction>
          </CardHeader>
          <CardContent>
            <ReportTable reports={reports.slice(0, 6)} openReport={openReport}/>
          </CardContent>
        </Card>

        <aside className="overview-datasets" aria-labelledby="overview-datasets-title">
          <header className="section-head">
            <h2 id="overview-datasets-title">数据集</h2>
            <Button size="xs" variant="ghost" type="button" onClick={() => navigate("data")}>
              查看全部 <ArrowUpRight aria-hidden="true"/>
            </Button>
          </header>
          {datasets.length ? (
            <ul className="dataset-index-list">
              {datasets.slice(0, 5).map(dataset => (
                <li key={dataset.id}>
                  <Database className="dataset-icon" aria-hidden="true" size={16}/>
                  <div>
                    <strong>{dataset.name}</strong>
                    <span>{sourceLabel(dataset.source_kind)} · {dataset.row_count.toLocaleString()} 条观测</span>
                  </div>
                </li>
              ))}
            </ul>
          ) : <p className="muted">尚未导入数据集。</p>}
        </aside>
      </div>
    </div>
  );
}
