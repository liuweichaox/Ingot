import {useEffect, useRef} from "react";
import {ArrowLeft, Download, ShieldCheck} from "lucide-react";
import {useTranslation} from "react-i18next";
import {QualityChart} from "../../components/charts/QualityChart";
import {Badge} from "../../components/ui/badge";
import {Button} from "../../components/ui/button";
import {Card, CardContent, CardHeader, CardTitle} from "../../components/ui/card";
import {api} from "../../services/api";
import {methods, sourceLabel} from "../../types/labels";
import type {Verification} from "../../types/research";
import type {WorkbenchState} from "../../types/workbench";
import {useReportChecks} from "./useReportChecks";
import {ReportTable} from "./ReportTable";
import {Results} from "./Results";

type ReportsProps = Pick<WorkbenchState,
  "datasets" | "reports" | "active" | "verified" | "setVerified" | "busy" | "path"
  | "run" | "exportReport" | "openReport" | "navigate"
> & {reportUnavailable: boolean};

export function Reports({
  datasets, reports, active, verified, setVerified, busy, path, run, exportReport,
  openReport, navigate, reportUnavailable,
}: ReportsProps) {
  const {t} = useTranslation();
  const batch = useReportChecks(path, reports);
  const detailTitle = useRef<HTMLHeadingElement>(null);
  const listTitle = useRef<HTMLHeadingElement>(null);
  const focusReportList = useRef(false);

  useEffect(() => {
    if (active) detailTitle.current?.focus();
    else if (focusReportList.current) {
      listTitle.current?.focus();
      focusReportList.current = false;
    }
  }, [active]);

  if (!active) {
    return (
      <section aria-labelledby="report-list-title">
        {reportUnavailable && <p role="status">{t("reportUnavailable")}</p>}
        <div className="section-head">
          <h2 id="report-list-title" ref={listTitle} tabIndex={-1}>{t("reportRegister")}</h2>
          {reports.length > 0 && <Button type="button" size="sm" variant="outline"
            disabled={busy && !batch.running}
            onClick={() => batch.running ? batch.stop() : void batch.start()}>
            <ShieldCheck aria-hidden="true"/>{t(batch.running ? "stopChecking" : "verifyAll")}
          </Button>}
        </div>
        {(batch.running || batch.checks.size > 0) && (
          <p role="status">{t("batchStatus", batch.summary)}. {t("validityUnverified")}</p>
        )}
        <ReportTable datasets={datasets} reports={reports} openReport={report => {
          batch.stop();
          openReport(report);
        }} checks={batch.checks}/>
      </section>
    );
  }

  const hasValidationPair = active.dataset_ids?.length === 2
    && ["regression", "multivariate", "hypotheses"].includes(active.method);
  const partitionColumns = active.partition_columns_checked;
  const linkedDatasets = active.dataset_ids ?? [];
  const checks = verified ? [
    {label: "reportIntegrityTitle", value: verified.report_integrity},
    {label: "dataIntegrityTitle", value: verified.dataset_integrity},
    {label: "replayTitle", value: verified.replay_verified},
  ] : [];

  return (
    <div className="report-reader">
      <header className="report-reader-header">
        <Button variant="ghost" size="sm" type="button" onClick={() => {
          focusReportList.current = true;
          navigate("reports");
        }}>
          <ArrowLeft aria-hidden="true"/>{t("reportRegister")}
        </Button>
        <div className="report-title-row">
          <div className="report-title">
            <h2 ref={detailTitle} tabIndex={-1}>{methods[active.method] ? t(methods[active.method]) : active.method}</h2>
            <Badge variant="secondary">{t(sourceLabel(active.source_kind))}</Badge>
          </div>
          <div className="actions">
            <Button size="sm" variant="outline" type="button" onClick={() => exportReport(active)}>
              <Download aria-hidden="true"/>{t("exportJson")}
            </Button>
            <Button size="sm" type="button" disabled={busy} onClick={() => void run(async () => {
              setVerified(await api<Verification>(path + "/reports/" + active.id + "/verify"));
            })}>
              <ShieldCheck aria-hidden="true"/>{t("verifyIntegrity")}
            </Button>
          </div>
        </div>
      </header>

      <div className="report-reader-layout">
        <section className="report-detail" aria-labelledby="scientific-results-title">
          <h3 id="scientific-results-title">{t("scientificResults")}</h3>
          {active.method === "profile" && <QualityChart key={active.id} report={active}/>}
          <Results method={active.method} report={active.report}/>
        </section>

        <aside className="report-evidence" aria-label={t("sourcesAndPartitions")}>
          {verified && (
            <Card size="sm" role="status">
              <CardHeader><CardTitle>{t("verificationResults")}</CardTitle></CardHeader>
              <CardContent>
                <dl className="report-checks">
                  {checks.map(({label, value}) => (
                    <div key={label}>
                      <dt>{t(label)}</dt>
                      <dd><Badge variant={value === false ? "destructive" : "outline"}>
                        {t(value === true ? "passed" : value === false ? "failed" : "unconfirmed")}
                      </Badge></dd>
                    </div>
                  ))}
                </dl>
                <p>{t("validityUnverified")}</p>
              </CardContent>
            </Card>
          )}
          <Card size="sm">
            <CardHeader><CardTitle>{t("sourcesAndPartitions")}</CardTitle></CardHeader>
            <CardContent className="report-source-content">
              {linkedDatasets.length > 0 && <dl>
                {linkedDatasets.map((id, index) => (
                  <div key={id}>
                    <dt>{t(hasValidationPair
                      ? index === 1 ? "validationSet" : active.method === "hypotheses" ? "explorationDataset" : "trainingSet"
                      : "dataset")}</dt>
                    <dd>{datasets.find(dataset => dataset.id === id)?.name ?? id}</dd>
                  </div>
                ))}
              </dl>}
              {partitionColumns && <p>
                {t("partitionCheck")}{partitionColumns.length
                  ? partitionColumns.map(column => column === "batch_id" ? t("batchId") : t("sampleId")).join(" · ") + t("doNotOverlap")
                  : t("observationIdsChecked")}
                {" "}{t("independenceUnverified")}
              </p>}
              <details>
                <summary>{t("reportIdentifier")}</summary>
                <code className="hash">{active.id}</code>
              </details>
            </CardContent>
          </Card>
        </aside>
      </div>
    </div>
  );
}
