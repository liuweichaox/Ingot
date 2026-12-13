import {ExampleProjectButton} from "./ExampleProjectButton";
import {ArrowUpRight, Folder, Plus, Trash2} from "lucide-react";
import {Badge} from "../../components/ui/badge";
import {Alert} from "../../components/ui/alert";
import {Dialog, DialogClose, DialogContent, DialogFooter, DialogHeader, DialogTitle, DialogTrigger} from "../../components/ui/dialog";
import {errorMessageKey} from "../../i18n/errors";
import {useTranslation} from "react-i18next";
import {useId, useState} from "react";
import { Button } from "../../components/ui/button";
import { Input as TextInput } from "../../components/ui/input";
import { Textarea } from "../../components/ui/textarea";
import type {WorkbenchState} from "../../types/workbench";
import {api, deleteResource} from "../../services/api";
import type {Project} from "../../types/research";

const projectStatus: Record<string, string> = {
  created: "created",
  profiled: "dataQualityChecked",
  analyzed: "analysisCompleted",
  experiment_designed: "experimentProposalGenerated",
};

type ProjectsProps = Pick<WorkbenchState, "projects" | "selected" | "busy" | "run" | "choose" | "openNewProject" | "reloadProjects" | "navigate">;

export function Projects({projects, selected, busy, run, choose, openNewProject, reloadProjects, navigate}: ProjectsProps) {
 const {t} = useTranslation();
 const formId = useId();
 const [createOpen, setCreateOpen] = useState(false);
 const [createError, setCreateError] = useState<Error | null>(null);
 const [title, setTitle] = useState("");
 const [question, setQuestion] = useState("");
 const [pendingDelete, setPendingDelete] = useState<string | null>(null);
 const [deleted, setDeleted] = useState<Project[] | null>(null);

 async function loadDeletedProjects() {
  setDeleted(await api<Project[]>("projects/deleted"));
 }

 function moveToTrash(project: Project) {
  void run(async () => {
   await deleteResource(`projects/${project.id}`);
   setPendingDelete(null);
   await reloadProjects();
   if (deleted !== null) await loadDeletedProjects();
  });
 }

 function restore(project: Project) {
  void run(async () => {
   await api(`projects/${project.id}/restore`, {});
   await reloadProjects();
   await loadDeletedProjects();
  });
 }


 function clearDraft() {
  setTitle("");
  setQuestion("");
  setCreateError(null);
 }

 async function createProject() {
  setCreateError(null);
  let project: Project;
  try {
   project = await api<Project>("projects", {title, question});
  } catch (cause) {
   setCreateError(cause instanceof Error ? cause : new Error(String(cause)));
   return;
  }
  setCreateOpen(false);
  clearDraft();
  await openNewProject(project.id);
 }

 return (
    <section aria-labelledby="project-list-heading">
      <div className="section-head">
        <h2 id="project-list-heading">{t("projectList")}</h2>
        <div className="actions">
          <Button size="sm" variant="outline" type="button" disabled={busy}
            aria-expanded={deleted !== null} onClick={() => {
              if (deleted !== null) setDeleted(null);
              else void run(loadDeletedProjects);
            }}><Trash2 aria-hidden="true"/>{t("trash")}</Button>
          <ExampleProjectButton run={run} busy={busy} openNewProject={openNewProject} variant="outline"/>
          <Dialog open={createOpen} onOpenChange={open => {
            if (busy) return;
            setCreateOpen(open);
            if (!open) clearDraft();
          }}>
            <DialogTrigger render={<Button size="sm" type="button" disabled={busy}/>}>
              <Plus aria-hidden="true"/>{t("newResearchProject")}
            </DialogTrigger>
            <DialogContent showCloseButton={false} className="max-h-[calc(100dvh-2rem)] overflow-y-auto">
              <DialogHeader><DialogTitle>{t("newResearchProject")}</DialogTitle></DialogHeader>
              <form id={formId} onSubmit={event => {event.preventDefault(); if (!busy) void run(createProject);}}>
                <label>{t("projectName")}
                  <TextInput required maxLength={200} disabled={busy} value={title} onChange={event => setTitle(event.target.value)}/>
                </label>
                <label>{t("researchQuestion")}
                  <Textarea required maxLength={2000} disabled={busy} value={question} onChange={event => setQuestion(event.target.value)}/>
                </label>
                {createError && <Alert variant="destructive">{t(errorMessageKey(createError))}</Alert>}
              </form>
              <DialogFooter>
                <DialogClose render={<Button size="sm" variant="outline" type="button" disabled={busy}/>}>{t("cancel")}</DialogClose>
                <Button size="sm" type="submit" form={formId} disabled={busy || !title.trim() || !question.trim()}>
                  {t("createProject")}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </div>
      </div>
      {projects.length === 0 && <p className="empty">{t("noResearchProjectsYet")}</p>}
      {projects.map(project => (
        <div key={project.id}>
          <div className="item project-row">
            <div className="project-row-content">
              <Folder size={18} aria-hidden="true"/>
              <div className="project-row-description">
                <h3>{project.title}</h3>
                <p>{project.question}</p>
                <div className="actions">
                  <Badge variant="secondary">{projectStatus[project.status] ? t(projectStatus[project.status]) : project.status}</Badge>
                  {project.id === selected && <Badge variant="outline">{t("currentProject269")}</Badge>}
                </div>
              </div>
            </div>
            <div className="actions">
              {project.id === selected
                ? <Button size="sm" variant="outline" type="button" onClick={() => navigate("overview")}>
                    {t("openProjectOverview")}<ArrowUpRight aria-hidden="true"/>
                  </Button>
                : <Button size="sm" variant="outline" type="button" disabled={busy}
                    onClick={() => choose(project.id)}>{t("switch")}</Button>}
              <Button size="icon-sm" variant="ghost" type="button" disabled={busy}
                title={t("delete")} aria-label={t("deleteProjectNamed", {title: project.title})} aria-expanded={pendingDelete === project.id}
                onClick={() => setPendingDelete(project.id)}><Trash2 aria-hidden="true"/></Button>
            </div>
          </div>
          {pendingDelete === project.id && (
            <div className="project-delete-confirm">
              <p>{t("moveProjectToTrash", {title: project.title})}</p>
              <div className="actions">
                <Button size="xs" variant="destructive" type="button" disabled={busy}
                  onClick={() => moveToTrash(project)}>{t("moveToTrash")}</Button>
                <Button size="xs" variant="outline" type="button" disabled={busy}
                  onClick={() => setPendingDelete(null)}>{t("cancel")}</Button>
              </div>
            </div>
          )}
        </div>
      ))}
      {deleted !== null && (
        <div className="project-trash">
          <h3>{t("trash")}</h3>
          {!deleted.length && <p className="muted">{t("trashIsEmpty")}</p>}
          {deleted.map(project => (
            <div className="item project-row" key={project.id}>
              <h3>{project.title}</h3>
              <Button size="xs" variant="outline" type="button" disabled={busy}
                aria-label={t("restoreProjectNamed", {title: project.title})} onClick={() => restore(project)}>{t("restore")}</Button>
            </div>
          ))}
        </div>
      )}
    </section>
 );
}
