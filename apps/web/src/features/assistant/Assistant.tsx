import {useRef, useState} from "react";
import {useTranslation} from "react-i18next";
import {Alert, AlertDescription} from "../../components/ui/alert";
import {Badge} from "../../components/ui/badge";
import {Button} from "../../components/ui/button";
import {Input} from "../../components/ui/input";
import {NativeSelect, NativeSelectOption} from "../../components/ui/native-select";
import {Textarea} from "../../components/ui/textarea";
import type {Dataset, Evidence} from "../../types/research";

type Props = {
  api: <T>(path: string, body?: unknown) => Promise<T>;
  run: (fn: () => Promise<void>) => Promise<void>;
  busy: boolean;
  path: string;
  datasets: Dataset[];
  reports: Evidence[];
  question: string;
  refresh: () => Promise<void>;
};

export function AssistantView({api, run, busy, path, datasets, question, refresh, reports}: Props) {
  const {t} = useTranslation();
  const [datasetId, setDatasetId] = useState("");
  const [prompt, setPrompt] = useState(question);
  const [includeKnowledge, setIncludeKnowledge] = useState(false);
  const [consent, setConsent] = useState(false);
  const [queued, setQueued] = useState("");
  const [suggestion, setSuggestion] = useState("");
  const [reviewer, setReviewer] = useState("");
  const [rationale, setRationale] = useState("");
  const [validation, setValidation] = useState("");
  const history = useRef<HTMLDetailsElement>(null);
  const suggestions = reports.filter(report => report.method === "ai_suggestion");
  const record = suggestions.find(report => report.id === suggestion);
  const review = reports.find(report => report.proposal_id === suggestion && report.method === "ai_review");
  const execution = reports.find(report => report.proposal_id === suggestion && report.method === "ai_execution");
  const plan = (record?.report.authorization as {plan?: {action: string}} | undefined)?.plan;
  const training = datasets.find(dataset => dataset.id === record?.report.dataset_id);
  const requiresValidation = plan?.action === "discover";

  return (
    <>
      <section className="assistant-section" aria-labelledby="model-suggestion-title">
        <h3 id="model-suggestion-title">{t("generateResearchSuggestions")}</h3>
        <form onSubmit={event => {
          event.preventDefault();
          void run(async () => {
            const response = await api<{id: string}>(path + "/assistant/suggest", {
              dataset_id: datasetId, question: prompt, include_knowledge: includeKnowledge, consent,
            });
            setSuggestion(response.id);
            setValidation("");
            setQueued("");
            setConsent(false);
            if (history.current) history.current.open = true;
            await refresh();
          });
        }}>
          <label>{t("dataset")}
            <NativeSelect className="w-full" required value={datasetId} onChange={event => {
              setDatasetId(event.target.value);
              setConsent(false);
            }}>
              <NativeSelectOption value="">{t("selectAnOption")}</NativeSelectOption>
              {datasets.map(dataset => <NativeSelectOption key={dataset.id} value={dataset.id}>{dataset.name}</NativeSelectOption>)}
            </NativeSelect>
          </label>
          <label>{t("researchQuestion")}
            <Textarea required maxLength={2000} value={prompt} onChange={event => {
              setPrompt(event.target.value);
              setConsent(false);
            }}/>
          </label>
          <div className="assistant-options">
            <label>
              <input type="checkbox" checked={includeKnowledge} onChange={event => {
                setIncludeKnowledge(event.target.checked);
                setConsent(false);
              }}/>
              {t("includeMatchingReviewedKnowledge")}
            </label>
            <label>
              <input type="checkbox" checked={consent} onChange={event => setConsent(event.target.checked)}/>
              {t("iAgreeToSendTheQuestionVariableDefinitionsRowCountAndSelectedKnowledgeToTheConfiguredModelService")}
            </label>
          </div>
          <Button size="sm" type="submit" disabled={busy || !datasetId || !consent}>{t("generateSuggestion")}</Button>
        </form>
      </section>

      <details className="assistant-disclosure" ref={history}>
        <summary>{t("reviewAndRunSuggestions")}</summary>
        <div className="assistant-flow">
          {suggestions.length === 0 ? <p>{t("noModelSuggestions")}</p> : (
            <label>{t("pastSuggestions")}
              <NativeSelect className="w-full" value={suggestion} onChange={event => {
                setSuggestion(event.target.value);
                setValidation("");
                setQueued("");
              }}>
                <NativeSelectOption value="">{t("selectAnOption")}</NativeSelectOption>
                {suggestions.map(item => (
                  <NativeSelectOption key={item.id} value={item.id}>{String(item.report.question ?? item.id)}</NativeSelectOption>
                ))}
              </NativeSelect>
            </label>
          )}
          {record && <>
            <Alert role="note"><AlertDescription>{t("modelSuggestionsRequireHumanReviewAndDoNotConstituteScientificEvidence")}</AlertDescription></Alert>
            <details>
              <summary>{t("modelSuggestionDetails")}</summary>
              <pre>{JSON.stringify(record.report, null, 2)}</pre>
            </details>
            {!review && (
              <form onSubmit={event => {
                event.preventDefault();
                const decision = (event.nativeEvent as SubmitEvent).submitter?.getAttribute("value") ?? "rejected";
                void run(async () => {
                  await api(path + "/assistant/" + suggestion + "/review", {
                    reviewer, rationale, decision, validation_id: decision === "accepted" && requiresValidation ? validation : null,
                  });
                  await refresh();
                });
              }}>
                <label>{t("reviewer")}<Input required value={reviewer} onChange={event => setReviewer(event.target.value)}/></label>
                <label>{t("reviewRationale")}<Textarea required value={rationale} onChange={event => setRationale(event.target.value)}/></label>
                {requiresValidation && (
                  <label>{t("independentValidationDataset")}
                    <NativeSelect className="w-full" value={validation} onChange={event => setValidation(event.target.value)}>
                      <NativeSelectOption value="">{t("selectAnOption")}</NativeSelectOption>
                      {datasets.filter(dataset => dataset.id !== training?.id && dataset.schema_sha256 === training?.schema_sha256
                        && dataset.source_kind === training?.source_kind).map(dataset => (
                        <NativeSelectOption key={dataset.id} value={dataset.id}>{dataset.name}</NativeSelectOption>
                      ))}
                    </NativeSelect>
                  </label>
                )}
                <div className="actions">
                  <Button size="sm" type="submit" value="accepted" disabled={busy || (requiresValidation && !validation)}>{t("acceptPlan")}</Button>
                  <Button size="sm" variant="outline" type="submit" value="rejected" disabled={busy}>{t("reject")}</Button>
                </div>
              </form>
            )}
            {review && <div className="actions">
              <span>{t("reviewDecisionTitle")}</span>
              <Badge variant="outline">{t(review.report.decision === "accepted" ? "accepted" : "rejected")}</Badge>
            </div>}
            {review?.report.decision === "accepted" && requiresValidation && (
              <Button size="sm" type="button" disabled={busy} onClick={() => void run(async () => {
                const job = await api<{job_id: string}>(path + "/assistant/" + suggestion + "/execute", {});
                setQueued(job.job_id);
                await refresh();
              })}>{execution ? t("reusePreviousRun") : t("submitReviewedResearchPlan")}</Button>
            )}
            {queued && <p role="status">{t("backgroundJobSubmitted")}{queued} {t("checkRunMonitor")}</p>}
            {execution && <details>
              <summary>{t("fullComputationRecord")}</summary>
              <pre>{JSON.stringify(execution.report, null, 2)}</pre>
            </details>}
          </>}
        </div>
      </details>
    </>
  );
}
