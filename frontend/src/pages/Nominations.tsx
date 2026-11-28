import React, { useCallback, useEffect, useMemo, useState } from "react";
import { Award, Search, UserCheck } from "lucide-react";
import { api } from "../api/client";
import type { PositionItem, Person, RankDef } from "../types";
import { PageHeader, Badge, Modal, Field, EmptyState, formatDate } from "../components/ui";
import { useToast } from "../context/ToastContext";

const Nominations: React.FC = () => {
  const { notify } = useToast();
  const [positions, setPositions] = useState<PositionItem[]>([]);
  const [ranks, setRanks] = useState<RankDef[]>([]);
  const [people, setPeople] = useState<Person[]>([]);
  const [search, setSearch] = useState("");
  const [vacantOnly, setVacantOnly] = useState(false);
  const [appointFor, setAppointFor] = useState<PositionItem | null>(null);
  const [replaceMode, setReplaceMode] = useState(false);

  const load = useCallback(() => {
    api.get<PositionItem[]>("/positions").then(setPositions).catch(() => {});
  }, []);

  useEffect(() => {
    load();
    api.get<RankDef[]>("/ranks").then(setRanks);
    api.get<Person[]>("/personnel?limit=2000").then(setPeople);
  }, [load]);

  const rankLabels = useMemo(() => {
    const map: Record<number, string> = {};
    for (const r of ranks) map[r.level] = r.labels["Terre"];
    return map;
  }, [ranks]);

  const rankLevels = useMemo(() => {
    const map: Record<string, number> = {};
    for (const r of ranks) map[r.code] = r.level;
    return map;
  }, [ranks]);

  const filtered = positions.filter((p) => {
    if (vacantOnly && p.holder) return false;
    if (search && !p.title.toLowerCase().includes(search.toLowerCase())
      && !(p.unit_name ?? "").toLowerCase().includes(search.toLowerCase())
      && !(p.holder ? `${p.holder.last_name} ${p.holder.first_name}`.toLowerCase().includes(search.toLowerCase()) : false))
      return false;
    return true;
  });

  const candidates = useMemo(() => {
    if (!appointFor) return [];
    return people
      .filter((p) => p.status !== "en_retraite" && p.status !== "en_attente")
      .map((p) => ({
        person: p,
        level: rankLevels[p.rank_code] ?? 0,
        qualified: (rankLevels[p.rank_code] ?? 0) >= appointFor.min_rank_level,
      }))
      .sort((a, b) => (b.qualified ? 1 : 0) - (a.qualified ? 1 : 0) || b.level - a.level);
  }, [appointFor, people, rankLevels]);

  const appoint = async (personId: number) => {
    if (!appointFor) return;
    try {
      await api.post(`/positions/${appointFor.id}/appoint?replace=${replaceMode}`,
        { person_id: personId });
      notify("Nomination enregistrée.");
      setAppointFor(null);
      setReplaceMode(false);
      load();
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  return (
    <div className="max-w-[1300px] mx-auto">
      <PageHeader
        title="Nominations et postes de commandement"
        subtitle="Nommez, relevez ou remplacez les titulaires — les incohérences de grade sont bloquées"
      />

      <div className="card p-3 mb-3 flex flex-wrap gap-3 items-center">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-4 h-4 absolute left-2.5 top-2.5 text-slate-400" />
          <input className="input pl-8 w-full" placeholder="Poste, unité ou titulaire…"
            value={search} onChange={(e) => setSearch(e.target.value)} />
        </div>
        <label className="flex items-center gap-1.5 text-[12px] text-slate-600 cursor-pointer">
          <input type="checkbox" checked={vacantOnly}
            onChange={(e) => setVacantOnly(e.target.checked)} />
          Postes vacants uniquement
        </label>
        <span className="text-[11.5px] text-slate-400">
          {positions.filter((p) => !p.holder).length} poste(s) vacant(s) sur {positions.length}
        </span>
      </div>

      <div className="card overflow-x-auto">
        <table className="w-full min-w-[860px]">
          <thead className="bg-slate-50 border-b border-slate-200">
            <tr>
              <th className="table-head px-3 py-2">Poste</th>
              <th className="table-head px-3 py-2">Unité</th>
              <th className="table-head px-3 py-2">Grade minimal</th>
              <th className="table-head px-3 py-2">Titulaire</th>
              <th className="table-head px-3 py-2">Prise de fonction</th>
              <th className="table-head px-3 py-2"></th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((p) => (
              <tr key={p.id} className="border-b border-slate-100 hover:bg-slate-50">
                <td className="px-3 py-2">
                  <span className="inline-flex items-center gap-1.5 text-[12.5px] font-medium text-slate-700">
                    {p.is_command && <Award className="w-3.5 h-3.5 text-navy-500" />}
                    {p.title}
                  </span>
                </td>
                <td className="px-3 py-2 text-[11.5px] text-slate-500">{p.unit_name ?? "—"}</td>
                <td className="px-3 py-2 text-[11.5px] text-slate-600">
                  {rankLabels[p.min_rank_level] ?? `niveau ${p.min_rank_level}`}
                </td>
                <td className="px-3 py-2">
                  {p.holder ? (
                    <span className="text-[12px] text-slate-700">
                      {p.holder.last_name} {p.holder.first_name}
                      <span className="text-slate-400 text-[10.5px] block">
                        {rankLabels[rankLevels[p.holder.rank_code] ?? 0] ?? p.holder.rank_code}
                      </span>
                    </span>
                  ) : (
                    <Badge tone="bg-red-100 text-red-600">Vacant</Badge>
                  )}
                </td>
                <td className="px-3 py-2 text-[11.5px] text-slate-500">
                  {p.holder ? formatDate(p.start_date) : "—"}
                </td>
                <td className="px-3 py-2">
                  <div className="flex gap-1.5">
                    {!p.holder && (
                      <button className="btn-primary !py-1 !px-2 text-[11px]"
                        onClick={() => setAppointFor(p)}>
                        <UserCheck className="w-3 h-3" /> Nommer
                      </button>
                    )}
                    {p.holder && (
                      <>
                        <button className="btn-secondary !py-1 !px-2 text-[11px]"
                          onClick={() => { setAppointFor(p); setReplaceMode(true); }}>
                          Remplacer
                        </button>
                        <button className="btn-danger !py-1 !px-2 text-[11px]"
                          onClick={async () => {
                            try {
                              await api.post(`/positions/${p.id}/relieve`);
                              notify("Titulaire relevé de ses fonctions.");
                              load();
                            } catch (e: any) {
                              notify(e.message, "error");
                            }
                          }}>
                          Relever
                        </button>
                      </>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {filtered.length === 0 && <EmptyState message="Aucun poste trouvé." />}
      </div>

      <Modal open={appointFor !== null} width="max-w-2xl"
        title={replaceMode ? "Remplacer le titulaire" : "Nommer à un poste"}
        onClose={() => { setAppointFor(null); setReplaceMode(false); }}>
        <p className="text-[12.5px] text-slate-600 mb-1">
          Poste : <strong>{appointFor?.title}</strong> — {appointFor?.unit_name}
        </p>
        <p className="text-[11.5px] text-slate-500 mb-4">
          Grade minimal recommandé : {rankLabels[appointFor?.min_rank_level ?? 0]}.
          Les militaires dont le grade est insuffisant ne peuvent pas être nommés.
        </p>
        <input className="input w-full mb-2" placeholder="Rechercher un militaire…"
          value={search} onChange={(e) => setSearch(e.target.value)} />
        <div className="border border-slate-200 rounded h-72 overflow-y-auto divide-y divide-slate-50">
          {candidates
            .filter((c) => !search
              || `${c.person.last_name} ${c.person.first_name}`.toLowerCase().includes(search.toLowerCase()))
            .slice(0, 80)
            .map((c) => (
              <div key={c.person.id} className="flex items-center justify-between px-3 py-2">
                <div>
                  <span className="text-[12.5px] text-slate-700">
                    {c.person.last_name} {c.person.first_name}
                  </span>
                  <span className="text-[10.5px] text-slate-400 block">
                    {rankLabels[c.level] ?? c.person.rank_code} · {c.person.unit_name ?? "—"}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  {!c.qualified && <Badge tone="bg-red-100 text-red-600">Grade insuffisant</Badge>}
                  <button className={`btn !py-1 !px-2 text-[11px] ${c.qualified ? "bg-navy-700 text-white hover:bg-navy-600" : "bg-slate-100 text-slate-400 cursor-not-allowed"}`}
                    disabled={!c.qualified}
                    onClick={() => appoint(c.person.id)}>
                    Nommer
                  </button>
                </div>
              </div>
            ))}
        </div>
        {replaceMode && (
          <p className="text-[11.5px] text-amber-700 bg-amber-50 border border-amber-200 rounded px-3 py-2 mt-3">
            Mode remplacement : le titulaire actuel sera relevé de ses fonctions.
          </p>
        )}
      </Modal>
    </div>
  );
};

export default Nominations;
