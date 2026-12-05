import {useState} from "react";
import { Button } from "../../components/ui/button";
import { Input as TextInput } from "../../components/ui/input";
import { Textarea } from "../../components/ui/textarea";
import type {WorkbenchState} from "../../types/workbench";
import {api} from "../../services/api";
import type {Project} from "../../types/research";

const projectStatus: Record<string, string> = {
  created: "已创建",
  profiled: "已分析数据质量",
  analyzed: "已完成分析",
  experiment_designed: "已生成实验提案",
};

type ProjectsProps = Pick<WorkbenchState, "projects" | "selected" | "busy" | "run" | "choose" | "openNewProject">;

export function Projects({projects, selected, busy, run, choose, openNewProject}: ProjectsProps) {
 const [title, setTitle] = useState("");
 const [question, setQuestion] = useState("");

 async function createProject() {
  const project = await api<Project>("projects", {title, question});
  setTitle("");
  setQuestion("");
  await openNewProject(project.id);
 }

 return (
  <div className="project-layout">
    <section>
      <h2>项目列表</h2>
      {projects.length === 0 && <p className="empty">还没有研究项目。</p>}
      {projects.map(project => (
        <div className="item project-row" key={project.id}>
          <div>
            <h3>{project.title}</h3>
            <p>{project.question}</p>
            <small>{projectStatus[project.status] ?? project.status}</small>
          </div>
          {project.id === selected ? <span className="current-project">当前项目</span> :
            <Button size="xs" variant="outline" type="button" className="secondary" disabled={busy} onClick={() => choose(project.id)}>切换</Button>}
        </div>
      ))}
    </section>
    <section><h2>创建研究项目</h2><form onSubmit={e=>{e.preventDefault();void run(createProject)}}><label>项目名称<TextInput required maxLength={200} value={title} onChange={e=>setTitle(e.target.value)}/></label><label>科研问题<Textarea required maxLength={2000} value={question} onChange={e=>setQuestion(e.target.value)}/></label><Button size="xs" variant="default" type="submit" disabled={busy}>创建项目</Button></form></section>
  </div>
 );
}
