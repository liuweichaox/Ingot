import {useEffect, useRef, useState} from "react";
import {api, ApiError} from "../../services/api";
import type {Evidence, Verification} from "../../types/research";

export type CheckStatus = "replayed" | "failed" | "unconfirmed" | "checkUnavailable";

async function checkReport(path: string, report: Evidence): Promise<CheckStatus> {
  try {
    const result = await api<Verification>(path + "/reports/" + report.id + "/verify");
    if (!result.report_integrity || result.replay_verified === false ||
        result.report_id !== report.id || result.sha256 !== report.sha256) return "failed";
    return result.replay_verified === true && result.dataset_integrity ? "replayed" : "unconfirmed";
  } catch (error) {
    if (error instanceof ApiError && ["report_integrity_failure", "dataset_integrity_failure"].includes(error.code)) {
      return "failed";
    }
    return "checkUnavailable";
  }
}

export function useReportChecks(path: string, reports: Evidence[]) {
  const [checks, setChecks] = useState(new Map<string, CheckStatus>());
  const [running, setRunning] = useState(false);
  const generation = useRef(0);

  useEffect(() => {
    setChecks(new Map());
    setRunning(false);
    return () => { generation.current++; };
  }, [path, reports]);

  function stop() {
    generation.current++;
    setRunning(false);
  }

  async function start() {
    const current = ++generation.current;
    setRunning(true);
    setChecks(new Map());
    // Limit replay to one request at a time. Ignore late results after a stop or project change.
    for (const report of reports) {
      const status = await checkReport(path, report);
      if (current !== generation.current) return;
      setChecks(previous => new Map(previous).set(report.id, status));
    }
    setRunning(false);
  }

  const statuses = [...checks.values()];
  const reproduced = statuses.filter(status => status === "replayed").length;
  const failed = statuses.filter(status => status === "failed").length;
  const summary = {
    done: checks.size, total: reports.length, reproduced, failed,
    unknown: checks.size - reproduced - failed,
  };
  return {checks, summary, running, start, stop};
}
