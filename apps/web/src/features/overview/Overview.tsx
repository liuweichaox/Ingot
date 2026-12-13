import {useTranslation} from "react-i18next";
import {ArrowUpRight, Database, FileText, FolderOpen} from "lucide-react";
import { Card, CardAction, CardContent, CardHeader, CardTitle } from "../../components/ui/card";
import { Button } from "../../components/ui/button";
import type {WorkbenchState} from "../../types/workbench";
import {sourceLabel} from "../../types/labels";
import {ExampleProjectButton} from "../projects/ExampleProjectButton";
import {ReportTable} from "../evidence/ReportTable";

type OverviewProps = Pick<WorkbenchState, "projects" | "current" | "datasets" | "reports" | "navigate" | "openReport" | "run" | "busy" | "openNewProject">;

export function Overview({projects, current, datasets, reports, navigate, openReport, run, busy, openNewProject}: OverviewProps) {
 const {t, i18n} = useTranslation();
 const number = new Intl.NumberFormat(i18n.resolvedLanguage);
  if (!current) {
    const hasProjects = projects.length > 0;
    return (
      <section className="overview-empty" aria-labelledby="overview-empty-title">
        <div className="overview-empty-content">
          <FolderOpen size={24} aria-hidden="true"/>
          <h2 id="overview-empty-title">{t(hasProjects ? "selectAResearchProject253" : "noResearchProjectsYet")}</h2>
          {!hasProjects && <>
            <p>{t("exampleDescription")}</p>
            <ExampleProjectButton run={run} busy={busy} openNewProject={openNewProject}/>
          </>}
          <Button size="sm" variant={hasProjects ? "default" : "outline"} type="button" onClick={() => navigate("projects")}>
            {t("researchProjects")}<ArrowUpRight aria-hidden="true"/>
          </Button>
        </div>
      </section>
    );
  }

  const latestAnalysis = reports.find(report => ["regression", "multivariate", "hypotheses"].includes(report.method));
  const profiled = new Set(reports.filter(report => report.method === "profile").flatMap(report => report.dataset_ids ?? []));
  const hasMatchingSchemas = new Set(datasets.map(dataset => dataset.source_kind + ":" + dataset.schema_sha256)).size < datasets.length;
  const nextStep = latestAnalysis
    ? {label: "reviewLatestAnalysis", go: () => openReport(latestAnalysis)}
    : !datasets.length
      ? {label: "industrialData", go: () => navigate("data")}
      : datasets.some(dataset => !profiled.has(dataset.id))
        ? {label: "dataQualityCheck", go: () => navigate("data")}
        : !hasMatchingSchemas
          ? {label: "industrialData", go: () => navigate("data")}
          : {label: "scientificComputing", go: () => navigate("model")};

  return (
    <div className="project-overview">
      <section className="project-brief" aria-labelledby="project-title">
        <div className="project-summary">
          <h2 id="project-title">{current.title}</h2>
          <p>{current.question}</p>
          <div className="overview-next-step">
            <Button size="sm" type="button" onClick={nextStep.go}>
              {t(nextStep.label)}<ArrowUpRight aria-hidden="true"/>
            </Button>
          </div>
        </div>
        <dl className="project-index">
          <div><dt><Database aria-hidden="true" size={14}/>{t("importedDatasets")}</dt><dd>{number.format(datasets.length)}</dd></div>
          <div><dt><FileText aria-hidden="true" size={14}/>{t("projectReports")}</dt><dd>{number.format(reports.length)}</dd></div>
        </dl>
      </section>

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

        <Card className="overview-datasets">
          <CardHeader>
            <CardTitle role="heading" aria-level={2}>{t("dataset")}</CardTitle>
            <CardAction>
              <Button size="xs" variant="ghost" type="button" onClick={() => navigate("data")}>{t("viewAll") + " "}<ArrowUpRight aria-hidden="true"/>
              </Button>
            </CardAction>
          </CardHeader>
          <CardContent>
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
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
