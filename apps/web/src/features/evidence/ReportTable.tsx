import {useState} from "react";
import {
  createColumnHelper, flexRender, getCoreRowModel, getSortedRowModel, useReactTable,
  type SortingState,
} from "@tanstack/react-table";
import {ArrowDown, ArrowUp, ArrowUpDown} from "lucide-react";
import {Badge} from "../../components/ui/badge";
import {Button} from "../../components/ui/button";
import {Table, TableBody, TableCell, TableHead, TableHeader, TableRow} from "../../components/ui/table";
import type {Evidence} from "../../types/research";
import {methods, sourceLabel} from "../../types/labels";

const reportTime = new Intl.DateTimeFormat("zh-CN", {
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  hour12: false,
});

const column = createColumnHelper<Evidence>();
const columns = [
  column.accessor("method", {header: "科研方法", cell: info => methods[info.getValue()] ?? info.getValue()}),
  column.accessor("source_kind", {header: "来源", cell: info => (
    <Badge variant="secondary">{sourceLabel(info.getValue())}</Badge>
  )}),
  column.accessor("created_at", {
    header: "生成时间",
    sortingFn: (left, right) => Date.parse(left.original.created_at) - Date.parse(right.original.created_at),
    cell: info => {
      const value = info.getValue();
      const timestamp = new Date(value);
      return <time dateTime={value}>{Number.isNaN(timestamp.getTime()) ? "—" : reportTime.format(timestamp)}</time>;
    },
  }),
];

export function ReportTable({reports, openReport}: {reports: Evidence[]; openReport: (report: Evidence) => void}) {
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
  if (!reports.length) return <p className="empty">暂无科研报告</p>;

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
            <TableHead scope="col" className="text-right">操作</TableHead>
          </TableRow>
        ))}
      </TableHeader>
      <TableBody>
        {table.getRowModel().rows.map(row => (
          <TableRow key={row.id}>
            {row.getVisibleCells().map(cell => (
              <TableCell key={cell.id}>{flexRender(cell.column.columnDef.cell, cell.getContext())}</TableCell>
            ))}
            <TableCell className="text-right">
              <Button type="button" size="xs" variant="ghost" onClick={() => openReport(row.original)}>查看证据</Button>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
