import {useEffect, useState} from "react";
import {useTranslation} from "react-i18next";
import {Alert} from "../../components/ui/alert";
import {Button} from "../../components/ui/button";
import {Input} from "../../components/ui/input";
import {NativeSelect, NativeSelectOption} from "../../components/ui/native-select";
import {errorMessageKey} from "../../i18n/errors";
import {api, ApiError} from "../../services/api";
import {methods} from "../../types/labels";
import type {Evidence} from "../../types/research";
import type {WorkbenchState} from "../../types/workbench";

type AnalysisProps = Pick<WorkbenchState, "selected" | "tab" | "datasets" | "busy" | "path" | "run" | "refresh" | "openReport" | "navigate">;
type PairCheck = {key: string} & ({columns: string[]} | {error: Error});

export function Analysis({selected, tab, datasets, busy, path, run, refresh, openReport, navigate}: AnalysisProps) {
  const {t} = useTranslation();
  const discovery = tab === "discovery";
  const [training, setTraining] = useState("");
  const [validation, setValidation] = useState("");
  const [model, setModel] = useState("regression");
  const [features, setFeatures] = useState<string[]>([]);
  const [threshold, setThreshold] = useState(0.3);
  const [attempt, setAttempt] = useState(0);
  const [check, setCheck] = useState<PairCheck | null>(null);
  const method = discovery ? "hypotheses" : model;
  const train = datasets.find(dataset => dataset.id === training);
  const candidates = datasets.filter(dataset => dataset.id !== training
    && dataset.schema_sha256 === train?.schema_sha256 && dataset.source_kind === train?.source_kind);
  const pairKey = JSON.stringify([path, training, validation, attempt]);
  const currentCheck = check?.key === pairKey ? check : null;
  const active = tab === "model" || discovery;
  const canCheck = active && !!train && candidates.some(dataset => dataset.id === validation);
  const response = train?.variables.find(variable => variable.role === "response");
  const partitionPassed = currentCheck && "columns" in currentCheck;
  const partitionError = currentCheck && "error" in currentCheck ? currentCheck.error : null;
  const ready = canCheck && partitionPassed && features.length > 0
    && (method !== "regression" || features.length === 1);

  useEffect(() => { setFeatures([]); }, [method]);

  useEffect(() => {
    if (!canCheck) return;
    let cancelled = false;
    api<{partition_columns_checked: string[]}>(path + "/dataset-analysis/check", {
      training_id: training, validation_id: validation,
    }).then(
      result => {
        if (!cancelled) setCheck({key: pairKey, columns: result.partition_columns_checked});
      },
      cause => {
        if (!cancelled) setCheck({key: pairKey, error: cause instanceof Error ? cause : new Error(String(cause))});
      },
    );
    return () => { cancelled = true; };
  }, [canCheck, pairKey, path, training, validation]);

  if (!selected) return <section><p>{t("selectAResearchProjectFirst")}</p></section>;
  const context = partitionError instanceof ApiError ? partitionError.context : undefined;

  return (
    <section className="analysis-form form-surface">
      <h2>{t("methodAndData")}</h2>
      <form onSubmit={event => {
        event.preventDefault();
        if (!ready || busy) return;
        void run(async () => {
          const report = await api<Evidence>(path + "/dataset-analysis", {
            training_id: training, validation_id: validation, method, features, threshold,
          });
          await refresh(selected);
          openReport(report);
        });
      }}>
        <label className="field-short">{t("researchMethod")}
          <NativeSelect className="w-full" value={method} onChange={event => setModel(event.target.value)}>
            {(discovery ? ["hypotheses"] : ["regression", "multivariate"]).map(value => (
              <NativeSelectOption key={value} value={value}>{t(methods[value])}</NativeSelectOption>
            ))}
          </NativeSelect>
        </label>
        <div className="fields">
          <label>{t(discovery ? "explorationDataset" : "trainingDataset")}
            <NativeSelect className="w-full" value={training} onChange={event => {
              setTraining(event.target.value);
              setValidation("");
              setFeatures([]);
            }}>
              <NativeSelectOption value="">{t(discovery ? "selectExplorationDataset" : "selectATrainingDataset")}</NativeSelectOption>
              {datasets.map(dataset => <NativeSelectOption key={dataset.id} value={dataset.id}>{dataset.name}</NativeSelectOption>)}
            </NativeSelect>
          </label>
          <label>{t("validationSet")}
            <NativeSelect className="w-full" disabled={!train || !candidates.length} value={validation}
              onChange={event => setValidation(event.target.value)}>
              <NativeSelectOption value="">{t("selectAValidationDataset")}</NativeSelectOption>
              {candidates.map(dataset => <NativeSelectOption key={dataset.id} value={dataset.id}>{dataset.name}</NativeSelectOption>)}
            </NativeSelect>
          </label>
        </div>

        {(!datasets.length || (train && !candidates.length)) && (
          <div className="actions">
            <span>{t(datasets.length ? "noMatchingValidationDataset" : "noDatasetsYet")}</span>
            <Button size="xs" variant="outline" type="button" onClick={() => navigate("data")}>{t("industrialData")}</Button>
          </div>
        )}
        {canCheck && !currentCheck && <p role="status">{t("checkingPartitions")}</p>}
        {partitionPassed && <p role="status">{t("partitionCheckPassed", {
          columns: [t("observationIdColumn"), ...currentCheck.columns].join(", "),
        })}</p>}
        {partitionError && <Alert variant="destructive" role="alert">
          <p>{t(errorMessageKey(partitionError), {...context,
            dataset: t(context?.side === "training" ? "trainingSet" : "validationSet"),
          })}</p>
          <div className="actions">
            <Button size="xs" variant="outline" type="button" onClick={() => navigate("data")}>{t("industrialData")}</Button>
            <Button size="xs" variant="ghost" type="button" onClick={() => setAttempt(previous => previous + 1)}>{t("retry")}</Button>
          </div>
        </Alert>}

        {response && <p>{t("analysisResponse", {name: response.name, unit: response.unit})}</p>}
        <fieldset>
          <legend>{t("features")}</legend>
          {!train && <p>{t(discovery ? "selectExplorationDataset" : "selectATrainingDatasetToSeeItsFeatures")}</p>}
          <div className="checks">
            {train?.variables.filter(variable => variable.role === "feature").map(variable => (
              <label key={variable.name}>
                <input type={method === "regression" ? "radio" : "checkbox"} name="feature"
                  checked={features.includes(variable.name)} onChange={() => setFeatures(previous =>
                    method === "regression" ? [variable.name] : previous.includes(variable.name)
                      ? previous.filter(value => value !== variable.name) : [...previous, variable.name])}/>
                {variable.name} ({variable.unit})
              </label>
            ))}
          </div>
        </fieldset>
        {discovery && <label className="field-number">{t("effectThreshold")}
          <Input type="number" min=".01" max=".99" step=".01" value={threshold} onChange={event => setThreshold(Number(event.target.value))}/>
        </label>}
        <Button size="sm" type="submit" disabled={!ready || busy}>{t("runAnalysis")}</Button>
      </form>
    </section>
  );
}
