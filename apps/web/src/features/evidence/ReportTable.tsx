import {useTranslation} from "react-i18next";
import type {TFunction} from "i18next";
import {useMemo, useState} from "react";
import {
  createColumnHelper, flexRender, getCoreRowModel, getSortedRowModel, useReactTable,
  type SortingState,
} from "@tanstack/react-table";
import {ArrowDown, ArrowUp, ArrowUpDown} from "lucide-react";
import {Badge} from "../../components/ui/badge";
import {Button} from "../../components/ui/button";
import {Table, TableBody, TableCell, TableHead, TableHeader, TableRow} from "../../components/ui/table";
import type {Dataset, Evidence} from "../../types/research";
import type {CheckStatus} from "./useReportChecks";
import {methods, sourceLabel} from "../../types/labels";

const column = createColumnHelper<Evidence>();

function reportColumns(t: TFunction, locale: string | undefined, datasets: Dataset[]) {
  const reportTime = new Intl.DateTimeFormat(locale, {dateStyle: "medium", timeStyle: "short"});

  const names = new Map(datasets.map(dataset => [dataset.id, dataset.name]));
  return [
    column.accessor("method", {header: t("researchMethod121"), cell: info => {
      const method = info.getValue();
      return methods[method] ? t(methods[method]) : method;
    }}),
    column.display({
      id: "datasets",
      header: t("linkedDatasets"),
      cell: ({row}) => row.original.dataset_ids?.map(id => names.get(id) ?? id).join(" · ") || "—",
    }),
    column.accessor("source_kind", {header: t("source"), cell: info => (
      <Badge variant="secondary">{t(sourceLabel(info.getValue()))}</Badge>
    )}),
    column.accessor("created_at", {
      header: t("createdAt"),
      sortingFn: (left, right) => Date.parse(left.original.created_at) - Date.parse(right.original.created_at),
      cell: info => {
        const value = info.getValue();
        const timestamp = new Date(value);
        return <time dateTime={value}>{Number.isNaN(timestamp.getTime()) ? "—" : reportTime.format(timestamp)}</time>;
      },
    }),
  ];
}

export function ReportTable({reports, datasets, openReport, checks}: {checks?: Map<string, CheckStatus>; reports: Evidence[]; datasets: Dataset[]; openReport: (report: Evidence) => void}) {
 const {t, i18n} = useTranslation();
  const locale = i18n.resolvedLanguage;
  const columns = useMemo(() => reportColumns(t, locale, datasets), [t, locale, datasets]);
  const [sorting, setSorting] = useState<SortingState>([]);
  const table = useReactTable({
    data: reports,
    columns,
    state: {sorting},
    onSortingChange: setSorting,
    getRowId: report => report.id,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });
  if (!reports.length) return <p className="empty">{t("noReportsYet")}</p>;

  return (
    <Table className="report-table">
      <TableHeader>
        {table.getHeaderGroups().map(group => (
          <TableRow key={group.id}>
            {group.headers.map(header => {
              const sorted = header.column.getIsSorted();
              const SortIcon = sorted === "asc" ? ArrowUp : sorted === "desc" ? ArrowDown : ArrowUpDown;
              const title = flexRender(header.column.columnDef.header, header.getContext());
              return (
                <TableHead key={header.id} scope="col"
                  aria-sort={sorted === "asc" ? "ascending" : sorted === "desc" ? "descending" : undefined}>
                  {header.column.id === "created_at" ? (
                    <Button type="button" size="xs" variant="ghost" onClick={header.column.getToggleSortingHandler()}>
                      {title}<SortIcon aria-hidden="true"/>
                    </Button>
                  ) : title}
                </TableHead>
              );
            })}
            {checks && <TableHead scope="col">{t("replayTitle")}</TableHead>}
            <TableHead scope="col" className="text-right">{t("actions")}</TableHead>
          </TableRow>
        ))}
      </TableHeader>
      <TableBody>
        {table.getRowModel().rows.map(row => (
          <TableRow key={row.id}>
            {row.getVisibleCells().map(cell => (
              <TableCell key={cell.id}>{flexRender(cell.column.columnDef.cell, cell.getContext())}</TableCell>
            ))}
            {checks && <TableCell>
              <Badge variant={checks.get(row.id) === "failed" ? "destructive" : "outline"}>
                {t(checks.get(row.id) ?? "notChecked")}
              </Badge>
            </TableCell>}
            <TableCell className="text-right">
              <Button type="button" size="xs" variant="ghost" onClick={() => openReport(row.original)}>{t("viewEvidence")}</Button>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
