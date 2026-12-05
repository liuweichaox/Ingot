import { LayoutDashboard, FolderOpen, Database, ChartNoAxesCombined, BookOpen, FlaskConical, ListChecks, TestTubes, Activity, Settings2 } from "lucide-react";

export const navigation = [
  {
    label: "工作区",
    items: [
      {key: "overview", icon: LayoutDashboard, path: "/", label: "科研概览"},
      {key: "projects", icon: FolderOpen, path: "/projects", label: "研究项目"},
      {key: "data", icon: Database, path: "/datasets", label: "工业数据"},
    ],
  },
  {
    label: "科研",
    items: [
      {key: "model", icon: ChartNoAxesCombined, path: "/analysis", label: "科学计算"},
      {key: "knowledge", icon: BookOpen, path: "/knowledge", label: "科学知识"},
      {key: "discovery", icon: FlaskConical, path: "/discovery", label: "科学发现"},
      {key: "autonomy", icon: ListChecks, path: "/research-tasks", label: "自主科研"},
      {key: "experiments", icon: TestTubes, path: "/experiments", label: "实验管理"},
    ],
  },
  {
    label: "管理",
    items: [
      {key: "monitor", icon: Activity, path: "/runs", label: "运行监控"},
      {key: "settings", icon: Settings2, path: "/settings", label: "系统设置"},
    ],
  },
];

export const evidencePage = {key: "reports", path: "/reports", label: "科研证据"};
export const modules = [...navigation.flatMap(group => group.items), evidencePage];

export function pageFromLocation(location: Location) {
  if (location.pathname === "/" && location.hash === "#settings") return "settings";
  const pathname = location.pathname.replace(/\/$/, "") || "/";
  return modules.find(page => page.path === pathname)?.key ?? "overview";
}

export function pathForPage(key: string) {
  return modules.find(page => page.key === key)?.path;
}
