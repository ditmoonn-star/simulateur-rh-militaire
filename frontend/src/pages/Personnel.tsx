import React, { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  createColumnHelper, flexRender, getCoreRowModel,
  getFilteredRowModel, getPaginationRowModel, getSortedRowModel,
  useReactTable, type SortingState,
} from "@tanstack/react-table";
import { Search, ChevronUp, ChevronDown, Eye } from "lucide-react";
import { api } from "../api/client";
import type { Person, RankDef } from "../types";
import { STATUS_LABELS } from "../types";
import { PageHeader, StatusBadge, formatDate } from "../components/ui";

const columnHelper = createColumnHelper<Person>();

const Personnel: React.FC = () => {
  const navigate = useNavigate();
  const [people, setPeople] = useState<Person[]>([]);
  const [ranks, setRanks] = useState<RankDef[]>([]);
  const [search, setSearch] = useState("");
  const [rankFilter, setRankFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [branchFilter, setBranchFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [sorting, setSorting] = useState<SortingState>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get<Person[]>("/personnel?limit=2000"),
      api.get<RankDef[]>("/ranks"),
    ]).then(([p, r]) => {
      setPeople(p);
      setRanks(r);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  const rankLabels = useMemo(() => {
    const map: Record<string, string> = {};
    for (const rank of ranks) map[rank.code] = rank.labels["Terre"] ?? rank.code;
    return map;
  }, [ranks]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return people.filter((p) => {
      if (q &&
        !p.last_name.toLowerCase().includes(q) &&
        !p.first_name.toLowerCase().includes(q) &&
        !p.matricule.toLowerCase().includes(q) &&
        !p.specialty.toLowerCase().includes(q) &&
        !(p.unit_name ?? "").toLowerCase().includes(q) &&
        !(p.position_title ?? "").toLowerCase().includes(q)) return false;
      if (rankFilter && p.rank_code !== rankFilter) return false;
      if (statusFilter && p.status !== statusFilter) return false;
      if (branchFilter && p.branch !== branchFilter) return false;
      if (categoryFilter && ranks.find((r) => r.code === p.rank_code)?.category !== categoryFilter)
        return false;
      return true;
    });
  }, [people, search, rankFilter, statusFilter, branchFilter, categoryFilter, ranks]);

  const columns = useMemo(
    () => [
      columnHelper.accessor("matricule", { header: "Matricule", cell: (c) => <span className="font-mono text-[11.5px]">{c.getValue()}</span> }),
      columnHelper.accessor("last_name", { header: "Nom" }),
      columnHelper.accessor("first_name", { header: "Prénom" }),
      columnHelper.accessor("rank_code", {
        header: "Grade",
        cell: (c) => rankLabels[c.getValue()] ?? c.getValue(),
      }),
      columnHelper.accessor("position_title", {
        header: "Fonction",
        cell: (c) => c.getValue() ?? <span className="text-slate-300">—</span>,
      }),
      columnHelper.accessor("unit_name", {
        header: "Unité",
        cell: (c) => c.getValue() ?? <span className="text-slate-300">—</span>,
      }),
      columnHelper.accessor("branch", { header: "Armée" }),
      columnHelper.accessor("specialty", { header: "Spécialité" }),
      columnHelper.accessor("incorporation_date", {
        header: "Incorporation",
        cell: (c) => formatDate(c.getValue()),
      }),
      columnHelper.accessor("status", {
        header: "Situation",
        cell: (c) => <StatusBadge status={c.getValue()} />,
      }),
      columnHelper.display({
        id: "actions",
        header: "",
        cell: () => (
          <button className="btn-secondary !py-1 !px-2" title="Ouvrir le dossier">
            <Eye className="w-3.5 h-3.5" />
          </button>
        ),
      }),
    ],
    [rankLabels]
  );

  const table = useReactTable({
    data: filtered,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    initialState: { pagination: { pageSize: 25 } },
  });

  return (
    <div className="max-w-[1500px] mx-auto">
      <PageHeader
        title="Effectifs"
        subtitle={`${filtered.length} militaire(s) — consultation et recherche globale`}
      />

      <div className="card p-3 mb-4">
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="w-4 h-4 absolute left-2.5 top-2.5 text-slate-400" />
            <input
              className="input pl-8 w-full"
              placeholder="Nom, prénom, matricule, unité, spécialité…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <select className="input" value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)}>
            <option value="">Toutes catégories</option>
            <option value="MR">Militaires du rang</option>
            <option value="SO">Sous-officiers</option>
            <option value="OS">Officiers subalternes</option>
            <option value="OSUP">Officiers supérieurs</option>
            <option value="OG">Officiers généraux</option>
          </select>
          <select className="input" value={rankFilter} onChange={(e) => setRankFilter(e.target.value)}>
            <option value="">Tous les grades</option>
            {ranks.map((r) => (
              <option key={r.code} value={r.code}>{r.labels["Terre"]}</option>
            ))}
          </select>
          <select className="input" value={branchFilter} onChange={(e) => setBranchFilter(e.target.value)}>
            <option value="">Toutes armées</option>
            {[...new Set(people.map((p) => p.branch))].map((b) => (
              <option key={b} value={b}>{b}</option>
            ))}
          </select>
          <select className="input" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">Toutes situations</option>
            {Object.entries(STATUS_LABELS).map(([code, label]) => (
              <option key={code} value={code}>{label}</option>
            ))}
          </select>
        </div>
      </div>

      <div className="card overflow-hidden">
        <table className="w-full">
          <thead className="bg-slate-50 border-b border-slate-200">
            {table.getHeaderGroups().map((hg) => (
              <tr key={hg.id}>
                {hg.headers.map((header) => (
                  <th key={header.id} className="table-head px-3 py-2.5 cursor-pointer select-none"
                    onClick={header.column.getToggleSortingHandler()}>
                    <span className="inline-flex items-center gap-1">
                      {flexRender(header.column.columnDef.header, header.getContext())}
                      {header.column.getIsSorted() === "asc" && <ChevronUp className="w-3 h-3" />}
                      {header.column.getIsSorted() === "desc" && <ChevronDown className="w-3 h-3" />}
                    </span>
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((row) => (
              <tr key={row.id}
                className="border-b border-slate-100 hover:bg-navy-50/50 cursor-pointer"
                onClick={() => navigate(`/personnel/${row.original.id}`)}>
                {row.getVisibleCells().map((cell) => (
                  <td key={cell.id} className="px-3 py-2">
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        {loading && <div className="text-center py-8 text-slate-400">Chargement…</div>}
        <div className="flex items-center justify-between px-4 py-2.5 border-t border-slate-200 text-[12px] text-slate-500">
          <span>
            {filtered.length} résultat(s) — page {table.getState().pagination.pageIndex + 1} / {Math.max(1, table.getPageCount())}
          </span>
          <div className="flex gap-1.5">
            <button className="btn-secondary !py-1" disabled={!table.getCanPreviousPage()}
              onClick={() => table.previousPage()}>Précédent</button>
            <button className="btn-secondary !py-1" disabled={!table.getCanNextPage()}
              onClick={() => table.nextPage()}>Suivant</button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Personnel;
