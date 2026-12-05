import {useTranslation} from "react-i18next";
import {useState} from "react";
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

type ProjectsProps = Pick<WorkbenchState, "projects" | "selected" | "busy" | "run" | "choose" | "openNewProject" | "reloadProjects">;

export function Projects({projects, selected, busy, run, choose, openNewProject, reloadProjects}: ProjectsProps) {
 const {t} = useTranslation();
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


 async function createProject() {
  const project = await api<Project>("projects", {title, question});
  setTitle("");
  setQuestion("");
  await openNewProject(project.id);
 }

 return (
  <div className="project-layout">
    <section>
      <div className="section-head">
        <h2>{t("projectList")}</h2>
        <Button size="xs" variant="ghost" type="button" disabled={busy}
          aria-expanded={deleted !== null} onClick={() => {
            if (deleted !== null) setDeleted(null);
            else void run(loadDeletedProjects);
          }}>{t("trash")}</Button>
      </div>
      {projects.length === 0 && <p className="empty">{t("noResearchProjectsYet")}</p>}
      {projects.map(project => (
        <div key={project.id}>
          <div className="item project-row">
            <div>
              <h3>{project.title}</h3>
              <p>{project.question}</p>
              <small>{projectStatus[project.status] ? t(projectStatus[project.status]) : project.status}</small>
            </div>
            <div className="actions">
              {project.id === selected ? <span className="current-project">{t("currentProject269")}</span> :
                <Button size="xs" variant="outline" type="button" disabled={busy}
                  onClick={() => choose(project.id)}>{t("switch")}</Button>}
              <Button size="xs" variant="ghost" type="button" disabled={busy}
                aria-label={t("deleteProjectNamed", {title: project.title})} aria-expanded={pendingDelete === project.id}
                onClick={() => setPendingDelete(project.id)}>{t("delete")}</Button>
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
    <section><h2>{t("newResearchProject")}</h2><form onSubmit={e=>{e.preventDefault();void run(createProject)}}><label>{t("projectName")}<TextInput required maxLength={200} value={title} onChange={e=>setTitle(e.target.value)}/></label><label>{t("researchQuestion")}<Textarea required maxLength={2000} value={question} onChange={e=>setQuestion(e.target.value)}/></label><Button size="xs" variant="default" type="submit" disabled={busy}>{t("createProject")}</Button></form></section>
  </div>
 );
}
