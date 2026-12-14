import { Factory, LayoutDashboard, FolderOpen, Database, ChartNoAxesCombined, BookOpen, FlaskConical, ListChecks, TestTubes, Activity, Settings2 } from "lucide-react";

export const navigation = [
  {
    label: "workspace",
    items: [
      {key: "molding", icon: Factory, path: "/", label: "molding"},
      {key: "overview", icon: LayoutDashboard, path: "/overview", label: "researchOverview"},
      {key: "projects", icon: FolderOpen, path: "/projects", label: "researchProjects"},
      {key: "data", icon: Database, path: "/datasets", label: "industrialData"},
    ],
  },
  {
    label: "research",
    items: [
      {key: "model", icon: ChartNoAxesCombined, path: "/analysis", label: "scientificComputing"},
      {key: "knowledge", icon: BookOpen, path: "/knowledge", label: "scientificKnowledge"},
      {key: "discovery", icon: FlaskConical, path: "/discovery", label: "scientificDiscovery"},
      {key: "autonomy", icon: ListChecks, path: "/research-tasks", label: "autonomousResearch"},
      {key: "experiments", icon: TestTubes, path: "/experiments", label: "experimentManagement"},
    ],
  },
  {
    label: "administration",
    items: [
      {key: "monitor", icon: Activity, path: "/runs", label: "runMonitor"},
      {key: "settings", icon: Settings2, path: "/settings", label: "systemSettings"},
    ],
  },
];

export const evidencePage = {key: "reports", path: "/reports", label: "researchEvidence"};
export const modules = [...navigation.flatMap(group => group.items), evidencePage];

export function pathForPage(key: string) {
  return modules.find(page => page.key === key)?.path;
}
