import React, { useEffect, useState } from "react";
import { Search } from "lucide-react";
import { api } from "../api/client";
import type { JournalEntry } from "../types";
import { PageHeader, Badge, EmptyState, formatDate } from "../components/ui";

const CATEGORY_TONES: Record<string, string> = {
  promotion: "bg-khaki-100 text-khaki-800",
  mutation: "bg-sky-100 text-sky-700",
  nomination: "bg-navy-100 text-navy-700",
  formation: "bg-purple-100 text-purple-700",
  retraite: "bg-slate-200 text-slate-600",
  recrutement: "bg-amber-100 text-amber-700",
  organisation: "bg-teal-100 text-teal-700",
  personnel: "bg-slate-100 text-slate-600",
  "système": "bg-slate-100 text-slate-400",
};

const Journal: React.FC = () => {
  const [entries, setEntries] = useState<JournalEntry[]>([]);
  const [categories, setCategories] = useState<string[]>([]);
  const [category, setCategory] = useState("");
  const [search, setSearch] = useState("");

  useEffect(() => {
    api.get<JournalEntry[]>("/journal?limit=500").then(setEntries).catch(() => {});
    api.get<string[]>("/journal/categories").then(setCategories).catch(() => {});
  }, []);

  const loadCategory = (cat: string) => {
    setCategory(cat);
    const query = cat ? `?category=${encodeURIComponent(cat)}&limit=500` : "?limit=500";
    api.get<JournalEntry[]>(`/journal${query}`).then(setEntries).catch(() => {});
  };

  const filtered = entries.filter((e) =>
    !search || e.message.toLowerCase().includes(search.toLowerCase()));

  return (
    <div className="max-w-[1100px] mx-auto">
      <PageHeader
        title="Journal administratif"
        subtitle="Chronologie de toutes les décisions enregistrées dans la base"
      />

      <div className="card p-3 mb-3 flex flex-wrap gap-2 items-center">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-4 h-4 absolute left-2.5 top-2.5 text-slate-400" />
          <input className="input pl-8 w-full" placeholder="Rechercher dans le journal…"
            value={search} onChange={(e) => setSearch(e.target.value)} />
        </div>
        <select className="input" value={category} onChange={(e) => loadCategory(e.target.value)}>
          <option value="">Toutes les catégories</option>
          {categories.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>
      </div>

      <div className="card">
        <div className="divide-y divide-slate-100">
          {filtered.map((entry) => (
            <div key={entry.id} className="flex items-start gap-3 px-5 py-2.5">
              <span className="text-[11.5px] text-slate-400 w-24 shrink-0 pt-0.5">
                {formatDate(entry.entry_date)}
              </span>
              <Badge tone={CATEGORY_TONES[entry.category] ?? "bg-slate-100 text-slate-600"}>
                {entry.category}
              </Badge>
              <span className="text-[12.5px] text-slate-700 flex-1">{entry.message}</span>
              {entry.person_id && (
                <a href={`/personnel/${entry.person_id}`}
                  className="text-[11px] text-navy-500 hover:underline shrink-0 pt-0.5">
                  voir le dossier
                </a>
              )}
            </div>
          ))}
        </div>
        {filtered.length === 0 && <EmptyState message="Aucune entrée de journal." />}
      </div>
    </div>
  );
};

export default Journal;
