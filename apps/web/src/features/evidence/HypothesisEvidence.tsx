import {useTranslation} from "react-i18next";
import {Badge} from "../../components/ui/badge";
import {Card, CardContent, CardHeader, CardTitle} from "../../components/ui/card";
import {Table, TableBody, TableCell, TableHead, TableHeader, TableRow} from "../../components/ui/table";

type Stage = {
  stage?: string;
  estimate?: {n?: number; interval?: [number, number] | null};
  assessment?: {status?: string};
};

export type HypothesisRecord = {
  id?: string;
  hypothesis?: {feature?: string; response?: string; kind?: string};
  region?: [number, number];
  evidence?: Stage[];
  outcome?: string;
};

const outcomes = [
  ["replicated_association", "replicatedAssociation", "default"],
  ["not_supported", "hypothesisNotSupported", "secondary"],
  ["conflicting_evidence", "conflictingEvidence", "destructive"],
  ["inconclusive", "inconclusive", "outline"],
] as const;

const assessments = [
  ["supported", "supported", "default"],
  ["counterevidence", "counterevidence", "destructive"],
  ["inconclusive", "inconclusive", "outline"],
] as const;

const kinds = new Map([
  ["positive", "positiveAssociation"],
  ["negative", "negativeAssociation"],
  ["negligible", "negligibleAssociation"],
]);

function formatInterval(bounds?: [number, number] | null) {
  return bounds?.length === 2 && bounds.every(Number.isFinite)
    ? `[${bounds.map(value => Number(value.toPrecision(5))).join(", ")}]`
    : "—";
}

function StageCell({evidence}: {evidence?: Stage}) {
  const {t} = useTranslation();
  if (!evidence) return <TableCell>—</TableCell>;

  const assessment = assessments.find(([code]) => code === evidence.assessment?.status);
  return (
    <TableCell>
      <div className="hypothesis-stage">
        {assessment && <Badge variant={assessment[2]}>{t(assessment[1])}</Badge>}
        <span className="numeric">{formatInterval(evidence.estimate?.interval)}</span>
        {typeof evidence.estimate?.n === "number" && <span className="numeric">n = {evidence.estimate.n}</span>}
      </div>
    </TableCell>
  );
}

export function HypothesisEvidence({records}: {records: HypothesisRecord[]}) {
  const {t} = useTranslation();
  const counts = new Map<string, number>();
  records.forEach(({outcome}) => {
    if (outcome) counts.set(outcome, (counts.get(outcome) ?? 0) + 1);
  });

  return (
    <>
      <h3>{t("competingHypotheses")}</h3>
      {records.length === 0 ? <p>{t("noHypothesisEvidence")}</p> : (
        <>
          <div className="hypothesis-outcomes">
            {outcomes.map(([code, label]) => (
              <Card key={code} size="sm">
                <CardHeader><CardTitle>{t(label)}</CardTitle></CardHeader>
                <CardContent><strong className="numeric">{counts.get(code) ?? 0}</strong></CardContent>
              </Card>
            ))}
          </div>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead scope="col">{t("hypothesis")}</TableHead>
                <TableHead scope="col">{t("effectRegion")}</TableHead>
                <TableHead scope="col">{t("explorationDataset")}</TableHead>
                <TableHead scope="col">{t("validationSet")}</TableHead>
                <TableHead scope="col">{t("overallAssessment")}</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {records.map((record, index) => {
                const {feature, response, kind} = record.hypothesis ?? {};
                const kindLabel = kind && kinds.get(kind);
                const overall = outcomes.find(([code]) => code === record.outcome);
                return (
                  <TableRow key={record.id ?? index}>
                    <TableHead scope="row">
                      <div className="hypothesis-stage">
                        <span>{[feature, response].filter(Boolean).join(" · ") || record.id || "—"}</span>
                        {kindLabel && <span>{t(kindLabel)}</span>}
                      </div>
                    </TableHead>
                    <TableCell className="numeric">{formatInterval(record.region)}</TableCell>
                    <StageCell evidence={record.evidence?.find(item => item.stage === "exploration")}/>
                    <StageCell evidence={record.evidence?.find(item => item.stage === "validation")}/>
                    <TableCell>{overall ? <Badge variant={overall[2]}>{t(overall[1])}</Badge> : record.outcome ?? "—"}</TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        </>
      )}
    </>
  );
}
