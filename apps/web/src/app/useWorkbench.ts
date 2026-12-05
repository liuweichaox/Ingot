import {useEffect, useRef, useState} from "react";
import type {Project, Dataset, Evidence, Verification} from "../types/research";
import {api} from "../services/api";
import {pageFromLocation, pathForPage} from "./navigation";

export function useWorkbench() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [selected, setSelected] = useState("");
  const [tab, setPage] = useState(() => pageFromLocation(window.location));
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [reports, setReports] = useState<Evidence[]>([]);
  const [active, setActive] = useState<Evidence | null>(null);
  const [verified, setVerified] = useState<Verification | null>(null);
  const [pending, setPending] = useState(0);
  const [error, setError] = useState("");
  const [assistant, setAssistant] = useState(false);
  const projectKey = useRef("");

  async function run(task: () => Promise<void>) {
    setPending(count => count + 1);
    setError("");
    try {
      await task();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : String(cause));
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
    setActive(null);
    setVerified(null);
    if (key) await refresh(key);
  }

  useEffect(() => {
    void run(async () => {
      const initialProjects = await api<Project[]>("projects");
      setProjects(initialProjects);
      if (initialProjects.length) await selectProject(initialProjects[0].id);
    });
  }, []);

  useEffect(() => {
    if (window.location.pathname === "/" && window.location.hash === "#settings") {
      window.history.replaceState(null, "", "/settings" + window.location.search);
    }
    function onHistoryChange() {
      setPage(pageFromLocation(window.location));
      setActive(null);
      setVerified(null);
    }
    window.addEventListener("popstate", onHistoryChange);
    return () => window.removeEventListener("popstate", onHistoryChange);
  }, []);

  function navigate(page: string) {
    setTab(page);
    if (page === "settings") return;
    setActive(null);
    setVerified(null);
  }

  function setTab(page: string) {
    const url = pathForPage(page);
    if (!url) return;
    if (window.location.pathname !== url || window.location.hash) {
      window.history.pushState(null, "", url);
    }
    setPage(page);
  }

  function choose(key: string) {
    if (key !== projectKey.current) void run(() => selectProject(key));
  }

  async function openNewProject(key: string) {
    await selectProject(key);
    setTab("data");
  }

  function openReport(report: Evidence) {
    if (report.project_id !== projectKey.current) return;
    setActive(report);
    setVerified(null);
    setTab("reports");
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
    projects, selected, tab, datasets, reports, active, verified, setVerified, error,
    assistant, setAssistant, busy: pending > 0, path: "projects/" + selected,
    current: projects.find(project => project.id === selected),
    run, refresh, choose, navigate, openNewProject, openReport, exportReport,
  };
}
