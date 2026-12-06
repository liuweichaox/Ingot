import {useTranslation} from "react-i18next";
import { Alert } from "../../components/ui/alert";
import { Badge } from "../../components/ui/badge";
import { Button } from "../../components/ui/button";
import {useEffect, useState} from "react";
import {api} from "../../services/api";

const modelFields = {
  INGOT_MODEL_ENDPOINT: "serviceEndpoint",
  INGOT_MODEL_NAME: "modelName",
  INGOT_MODEL_API_KEY: "apiKey",
} as const;

type ModelField = keyof typeof modelFields;
type SettingsResponse = {
  status: "missing" | "invalid" | "configured";
  fields: Record<ModelField, boolean>;
  model: string;
};
const statusLabels = {
  missing: "configurationMissing",
  invalid: "invalidConfiguration",
  configured: "connectionNotTested",
};

export function Settings() {
 const {t} = useTranslation();
  const [settings, setSettings] = useState<SettingsResponse>();
  const [retry, setRetry] = useState(0);
  const [loadError, setLoadError] = useState(false);
  const [connection, setConnection] = useState<"testing" | "success" | "failure" | null>(null);

  useEffect(() => {
    let cancelled = false;
    api<SettingsResponse>("settings").then(
      result => { if (!cancelled) setSettings(result); },
      () => { if (!cancelled) setLoadError(true); },
    );
    return () => { cancelled = true; };
  }, [retry]);

  function refresh() {
    setSettings(undefined);
    setLoadError(false);
    setConnection(null);
    setRetry(value => value + 1);
  }

  async function testConnection() {
    setConnection("testing");
    try {
      await api("settings/model/test", {});
      setConnection("success");
    } catch {
      setConnection("failure");
    }
  }

  return (
    <section className="settings-card" aria-labelledby="model-service-heading" aria-busy={(!settings && !loadError) || connection === "testing"}>
      <div className="section-head">
        <h2 id="model-service-heading">{t("modelService")}</h2>
        {settings && (
          <Badge variant="secondary" role="status">
            {connection === "success" ? t("connected") : t(statusLabels[settings.status])}
          </Badge>
        )}
      </div>

      {loadError && <Alert variant="destructive" className="workbench-alert">{t("couldNotLoadSettings")}</Alert>}
      {!settings && !loadError && <p role="status" className="muted">{t("loadingSettings")}</p>}
      {settings && (
        <>
          <dl className="settings-fields">
            {(Object.keys(modelFields) as ModelField[]).map(field => (
              <div key={field}>
                <dt>{t(modelFields[field])}</dt>
                <dd>{settings.fields[field] ? (field === "INGOT_MODEL_NAME" ? settings.model : t("configured")) : t("notConfigured")}</dd>
              </div>
            ))}
          </dl>
        </>
      )}
      {settings?.status === "configured" && (
        <p id="model-test-note">{t("theTestSendsAFixedPromptAndMayIncurACharge")}</p>
      )}
      <div className="actions">
        {settings?.status === "configured" && (
          <Button size="sm" variant="default" type="button" aria-describedby="model-test-note" disabled={connection === "testing"} onClick={() => void testConnection()}>
            {connection === "testing" ? t("testing") : t("testConnection")}
          </Button>
        )}
        <Button size="sm" variant="outline" type="button" disabled={(!settings && !loadError) || connection === "testing"} onClick={refresh}>
          {loadError ? t("tryAgain") : t("refreshStatus")}
        </Button>
      </div>
      {connection === "failure" && <Alert variant="destructive" className="workbench-alert">{t("testFailed")}</Alert>}
      {settings && (
        <details>
          <summary>{t("configurationInstructions")}</summary>
          <p>{t("setTheseVariablesInTheApiEnvironmentThenRestartTheServer")}</p>
          <ul>{Object.keys(modelFields).map(field => <li key={field}><code>{field}</code></li>)}</ul>
        </details>
      )}
    </section>
  );
}
