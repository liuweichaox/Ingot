import {useLocation, useNavigate, useSearchParams} from "react-router";
import {useEffect, useRef, useState} from "react";
import type {Project, Dataset, Evidence, Verification} from "../types/research";
import {api} from "../services/api";
import {pathForPage} from "./navigation";

type ReportLink = {project: string; report: string};

export function useWorkbench(tab: string) {
  const location = useLocation();
  const routeTo = useNavigate();
  const [searchParams] = useSearchParams();
  const project = searchParams.get("project");
  const report = searchParams.get("report");
  const reportLink = tab === "reports" && project && report ? {project, report} : null;
  const linkedProject = reportLink?.project;
  const [projects, setProjects] = useState<Project[]>([]);
  const [selected, setSelected] = useState("");
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [reports, setReports] = useState<Evidence[]>([]);
  const [verification, setVerification] = useState<{report: string; result: Verification} | null>(null);
  const active = reportLink?.project === selected
    ? reports.find(report => report.id === reportLink.report) ?? null
    : null;
  const verified = verification?.report === active?.id ? verification?.result ?? null : null;

  function setVerified(result: Verification) {
    if (active) setVerification({report: active.id, result});
  }
  const [pending, setPending] = useState(0);
  const [error, setError] = useState<Error | null>(null);
  const [assistant, setAssistant] = useState(false);
  const projectKey = useRef("");

  async function run(task: () => Promise<void>) {
    setPending(count => count + 1);
    setError(null);
    try {
      await task();
    } catch (cause) {
      setError(cause instanceof Error ? cause : new Error(String(cause)));
    } finally {
      setPending(count => count - 1);
    }
  }

  async function refresh(key: string) {
    const [nextProjects, nextDatasets, nextReports] = await Promise.all([
      api<Project[]>("projects"),
      api<Dataset[]>(`projects/${key}/datasets`),
      api<Evidence[]>(`projects/${key}/reports`),
    ]);
    if (projectKey.current !== key) return;
    setProjects(nextProjects);
    setDatasets(nextDatasets);
    setReports(nextReports);
  }

  async function selectProject(key: string) {
    projectKey.current = key;
    setSelected(key);
    setDatasets([]);
    setReports([]);
    setVerification(null);
    if (key) await refresh(key);
  }

  useEffect(() => {
    void run(async () => {
      const initialProjects = await api<Project[]>("projects");
      setProjects(initialProjects);
      if (!projectKey.current && initialProjects.length) await selectProject(initialProjects[0].id);
    });
  }, []);

  useEffect(() => {
    if (linkedProject && linkedProject !== projectKey.current) void run(() => selectProject(linkedProject));
  }, [linkedProject]);

  useEffect(() => {
    setVerification(null);
  }, [location.key]);

  function navigate(page: string, link?: ReportLink) {
    const pathname = pathForPage(page);
    if (!pathname) return;
    const search = link ? "?" + new URLSearchParams(link) : "";
    if (pathname !== location.pathname || search !== location.search || location.hash) {
      routeTo({pathname, search});
    }
  }

  function choose(key: string) {
    if (key === projectKey.current) return;
    if (reportLink) navigate("reports");
    void run(() => selectProject(key));
  }

  async function openNewProject(key: string, page: "data" | "overview" = "data") {
    await selectProject(key);
    if (projectKey.current === key) navigate(page);
  }

  async function reloadProjects() {
    const nextProjects = await api<Project[]>("projects");
    setProjects(nextProjects);
    if (!nextProjects.some(project => project.id === projectKey.current)) {
      await selectProject(nextProjects[0]?.id ?? "");
    }
  }

  function openReport(report: Evidence) {
    if (report.project_id !== projectKey.current) return;
    setReports(previous => previous.some(item => item.id === report.id) ? previous : [report, ...previous]);
    setVerification(null);
    navigate("reports", {project: report.project_id, report: report.id});
  }

  function exportReport(report: Evidence) {
    const url = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)], {
      type: "application/json",
    }));
    const link = document.createElement("a");
    link.href = url;
    link.download = `ingot-${report.id}.json`;
    link.click();
    URL.revokeObjectURL(url);
  }

  return {
    projects, selected, tab, datasets, reports, active, reportLink, verified, setVerified, error,
    assistant, setAssistant, busy: pending > 0, path: "projects/" + selected,
    current: projects.find(project => project.id === selected),
    run, refresh, choose, navigate, openNewProject, reloadProjects, openReport, exportReport,
  };
}
