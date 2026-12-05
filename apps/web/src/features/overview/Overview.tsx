import {useTranslation} from "react-i18next";
import {ArrowUpRight, Database, FileText} from "lucide-react";
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "../../components/ui/card";
import { Button } from "../../components/ui/button";
import type {WorkbenchState} from "../../types/workbench";
import {sourceLabel} from "../../types/labels";
import {ReportTable} from "../evidence/ReportTable";

type OverviewProps = Pick<WorkbenchState, "current" | "datasets" | "reports" | "navigate" | "openReport">;

export function Overview({current, datasets, reports, navigate, openReport}: OverviewProps) {
 const {t} = useTranslation();
  if (!current) {
    return (
      <section className="project-brief">
        <h2>{t("selectAResearchProject253")}</h2>

        <Button size="xs" variant="default" type="button" onClick={() => navigate("projects")}>{t("openProjectList")}</Button>
      </section>
    );
  }

  const latestAnalysis = reports.find(report => ["regression", "multivariate", "hypotheses"].includes(report.method));
  const profiled = new Set(reports.filter(report => report.method === "profile").flatMap(report => report.dataset_ids ?? []));
  const hasMatchingSchemas = new Set(datasets.map(dataset => dataset.source_kind + ":" + dataset.schema_sha256)).size < datasets.length;
  const nextStep = latestAnalysis
    ? {description: "reviewLatestAnalysisDescription", label: "reviewLatestAnalysis", go: () => openReport(latestAnalysis)}
    : !datasets.length
      ? {description: "importFirstDatasetDescription", label: "industrialData", go: () => navigate("data")}
      : datasets.some(dataset => !profiled.has(dataset.id))
        ? {description: "checkDatasetQualityDescription", label: "dataQualityCheck", go: () => navigate("data")}
        : !hasMatchingSchemas
          ? {description: "prepareValidationDescription", label: "industrialData", go: () => navigate("data")}
          : {description: "runBaselineAnalysisDescription", label: "scientificComputing", go: () => navigate("model")};

  return (
    <div className="project-overview">
      <section className="project-brief" aria-labelledby="project-title">
        <div className="project-summary">
          <h2 id="project-title">{current.title}</h2>
          <p>{current.question}</p>
        </div>
        <dl className="project-index">
          <div><dt><Database aria-hidden="true" size={14}/>{t("importedDatasets")}</dt><dd>{datasets.length}</dd></div>
          <div><dt><FileText aria-hidden="true" size={14}/>{t("projectReports")}</dt><dd>{reports.length}</dd></div>
        </dl>
      </section>

      <Card size="sm" className="overview-next-step">
        <CardHeader>
          <CardTitle role="heading" aria-level={2}>{t("projectNextStep")}</CardTitle>
          <CardDescription>{t(nextStep.description)}</CardDescription>
        </CardHeader>
        <CardContent>
          <Button size="sm" type="button" onClick={nextStep.go}>{t(nextStep.label)}<ArrowUpRight aria-hidden="true"/></Button>
        </CardContent>
      </Card>

      <div className="overview-columns">
        <Card>
          <CardHeader>
            <CardTitle role="heading" aria-level={2}>{t("recentReports")}</CardTitle>
            <CardAction>
              <Button size="xs" variant="ghost" type="button" onClick={() => navigate("reports")}>{t("allReports") + " "}<ArrowUpRight aria-hidden="true"/>
              </Button>
            </CardAction>
          </CardHeader>
          <CardContent>
            <ReportTable datasets={datasets} reports={reports.slice(0, 6)} openReport={openReport}/>
          </CardContent>
        </Card>

        <aside className="overview-datasets" aria-labelledby="overview-datasets-title">
          <header className="section-head">
            <h2 id="overview-datasets-title">{t("dataset")}</h2>
            <Button size="xs" variant="ghost" type="button" onClick={() => navigate("data")}>{t("viewAll") + " "}<ArrowUpRight aria-hidden="true"/>
            </Button>
          </header>
          {datasets.length ? (
            <ul className="dataset-index-list">
              {datasets.slice(0, 5).map(dataset => (
                <li key={dataset.id}>
                  <Database className="dataset-icon" aria-hidden="true" size={16}/>
                  <div>
                    <strong>{dataset.name}</strong>
                    <span>{t(sourceLabel(dataset.source_kind))} · {t("observationCount", {count: dataset.row_count})}</span>
                  </div>
                </li>
              ))}
            </ul>
          ) : <p className="muted">{t("noDatasetsImportedYet")}</p>}
        </aside>
      </div>
    </div>
  );
}
