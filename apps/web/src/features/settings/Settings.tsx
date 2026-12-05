import { Alert } from "../../components/ui/alert";
import { Badge } from "../../components/ui/badge";
import { Button } from "../../components/ui/button";
import {useEffect, useState} from "react";
import {api} from "../../services/api";

const modelFields = {
  INGOT_MODEL_ENDPOINT: "服务地址",
  INGOT_MODEL_NAME: "模型名称",
  INGOT_MODEL_API_KEY: "API 密钥",
} as const;

type ModelField = keyof typeof modelFields;
type SettingsResponse = {
  status: "missing" | "invalid" | "configured";
  fields: Record<ModelField, boolean>;
  model: string;
};
const statusLabels = {
  missing: "配置缺失",
  invalid: "配置无效",
  configured: "待测试连接",
};

export function Settings() {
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
    <section className="settings-card" aria-busy={(!settings && !loadError) || connection === "testing"}>
      <div className="section-head">
        <h2>模型服务</h2>
        {settings && (
          <Badge variant="secondary">
            {connection === "success" ? "连接成功" : statusLabels[settings.status]}
          </Badge>
        )}
      </div>

      {loadError && <Alert variant="destructive" className="workbench-alert">读取设置失败。请确认本地 API 正在运行，然后重试。</Alert>}
      {!settings && !loadError && <p role="status" className="muted">正在读取设置…</p>}
      {settings && (
        <>
          <dl className="settings-fields">
            {(Object.keys(modelFields) as ModelField[]).map(field => (
              <div key={field}>
                <dt>{modelFields[field]}</dt>
                <dd>{settings.fields[field] ? (field === "INGOT_MODEL_NAME" ? settings.model : "已设置") : "未设置"}</dd>
              </div>
            ))}
          </dl>
          <details>
            <summary>配置方法</summary>
            <p>在 API 环境中设置下列变量后重启服务。地址需使用 HTTPS Chat Completions 端点。</p>
            <ul>{Object.keys(modelFields).map(field => <li key={field}><code>{field}</code></li>)}</ul>
          </details>
          {settings.status === "configured" && <p>测试发送固定文本，可能计费。</p>}
        </>
      )}
      <div className="actions">
        {settings?.status === "configured" && (
          <Button size="xs" variant="default" type="button" disabled={connection === "testing"} onClick={() => void testConnection()}>
            {connection === "testing" ? "正在测试…" : "测试连接"}
          </Button>
        )}
        <Button size="xs" variant="outline" type="button" className="secondary" disabled={(!settings && !loadError) || connection === "testing"} onClick={refresh}>
          {loadError ? "重试" : "刷新状态"}
        </Button>
      </div>
      {connection === "failure" && <Alert variant="destructive" className="workbench-alert">测试失败。请检查服务地址、模型名称、密钥和网络。</Alert>}
    </section>
  );
}
