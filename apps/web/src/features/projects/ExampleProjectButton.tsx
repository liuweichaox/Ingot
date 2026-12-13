import {FlaskConical} from "lucide-react";
import {useTranslation} from "react-i18next";
import {Button} from "../../components/ui/button";
import {api} from "../../services/api";
import type {Project} from "../../types/research";
import type {WorkbenchState} from "../../types/workbench";

type Props = Pick<WorkbenchState, "run" | "busy" | "openNewProject"> & {variant?: "default" | "outline"};

export function ExampleProjectButton({run, busy, openNewProject, variant}: Props) {
  const {t, i18n} = useTranslation();
  async function createExample() {
    const locale = i18n.resolvedLanguage === "zh-CN" ? "zh-CN" : "en";
    const project = await api<Project>("projects/example?locale=" + locale, {});
    await openNewProject(project.id, "overview");
  }

  return (
    <Button type="button" size="sm" variant={variant} disabled={busy} onClick={() => void run(createExample)}>
      <FlaskConical aria-hidden="true"/>{t("runExample")}
    </Button>
  );
}
