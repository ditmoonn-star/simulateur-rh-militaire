import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Check, X, CalendarClock, Search } from "lucide-react";
import { api } from "../api/client";
import type { EligiblePerson, PromotionRequest, RankDef } from "../types";
import { PageHeader, PromoBadge, Modal, Field, EmptyState, formatDate } from "../components/ui";
import { useToast } from "../context/ToastContext";

const TABS = [
  { id: "eligible", label: "Militaires éligibles" },
  { id: "pending", label: "Demandes en attente" },
  { id: "scheduled", label: "Promotions programmées" },
  { id: "history", label: "Historique" },
];

const Promotions: React.FC = () => {
  const navigate = useNavigate();
  const { notify } = useToast();
  const [tab, setTab] = useState("eligible");
  const [eligible, setEligible] = useState<EligiblePerson[]>([]);
  const [requests, setRequests] = useState<PromotionRequest[]>([]);
  const [ranks, setRanks] = useState<RankDef[]>([]);
  const [onlyEligible, setOnlyEligible] = useState(true);
  const [search, setSearch] = useState("");
  const [scheduleFor, setScheduleFor] = useState<{ personId: number; name: string } | null>(null);
  const [scheduleDate, setScheduleDate] = useState("");
  const [unitFilter, setUnitFilter] = useState("");

  const load = useCallback(() => {
    api.get<EligiblePerson[]>("/promotions/eligible").then(setEligible).catch(() => {});
    api.get<PromotionRequest[]>("/promotions").then(setRequests).catch(() => {});
  }, []);

  useEffect(() => {
    load();
    api.get<RankDef[]>("/ranks").then(setRanks);
  }, [load]);

  const rankLabel = (code: string) => ranks.find((r) => r.code === code)?.labels["Terre"] ?? code;

  const filteredEligible = eligible.filter((e) => {
    if (onlyEligible && !e.eligible) return false;
    if (search && !e.name.toLowerCase().includes(search.toLowerCase())
      && !e.matricule.toLowerCase().includes(search.toLowerCase())) return false;
    if (unitFilter && e.unit !== unitFilter) return false;
    return true;
  });

  const pending = requests.filter((r) => r.status === "proposee");
  const scheduled = requests.filter((r) => r.status === "programmee");
  const history = requests.filter((r) => r.status === "validee" || r.status === "refusee");

  const propose = async (personId: number) => {
    try {
      await api.post("/promotions", { person_id: personId, comment: "Proposition du bureau RH" });
      notify("Promotion proposée.");
      load();
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const decide = async (requestId: number, decision: string) => {
    try {
      await api.post(`/promotions/${requestId}/decision`, { decision, comment: "" });
      notify(decision === "validee" ? "Promotion validée et appliquée." : "Promotion refusée.");
      load();
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const schedule = async () => {
    if (!scheduleFor) return;
    try {
      await api.post(`/promotions/${scheduleFor.personId}/decision`, {
        decision: "validee",
        scheduled_date: scheduleDate || null,
        comment: "Avancement programmé",
      });
      notify("Promotion programmée : elle prendra effet à la date choisie.");
      setScheduleFor(null);
      setScheduleDate("");
      load();
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  return (
    <div className="max-w-[1500px] mx-auto">
      <PageHeader
        title="Gestion des promotions"
        subtitle="Avancements : conditions d'éligibilité, décisions administratives, programmation"
      />

      <div className="flex gap-1 border-b border-slate-200 mb-4">
        {TABS.map((t) => (
          <button key={t.id}
            className={`px-4 py-2 text-[12.5px] font-medium border-b-2 -mb-px ${
              tab === t.id ? "border-navy-600 text-navy-700" : "border-transparent text-slate-500 hover:text-slate-700"
            }`}
            onClick={() => setTab(t.id)}>
            {t.label}
            {t.id === "pending" && pending.length > 0 && (
              <span className="ml-1.5 badge bg-navy-100 text-navy-700">{pending.length}</span>
            )}
          </button>
        ))}
      </div>

      {tab === "eligible" && (
        <div>
          <div className="card p-3 mb-3 flex flex-wrap gap-2 items-center">
            <div className="relative flex-1 min-w-[220px]">
              <Search className="w-4 h-4 absolute left-2.5 top-2.5 text-slate-400" />
              <input className="input pl-8 w-full" placeholder="Rechercher un militaire…"
                value={search} onChange={(e) => setSearch(e.target.value)} />
            </div>
            <select className="input" value={unitFilter} onChange={(e) => setUnitFilter(e.target.value)}>
              <option value="">Toutes les unités</option>
              {[...new Set(eligible.map((e) => e.unit).filter(Boolean))].map((u) => (
                <option key={u} value={u!}>{u}</option>
              ))}
            </select>
            <label className="flex items-center gap-1.5 text-[12px] text-slate-600 cursor-pointer">
              <input type="checkbox" checked={onlyEligible}
                onChange={(e) => setOnlyEligible(e.target.checked)} />
              N'afficher que les éligibles
            </label>
          </div>

          <div className="card overflow-x-auto">
            <table className="w-full min-w-[900px]">
              <thead className="bg-slate-50 border-b border-slate-200">
                <tr>
                  <th className="table-head px-3 py-2">Militaire</th>
                  <th className="table-head px-3 py-2">Grade actuel</th>
                  <th className="table-head px-3 py-2">Cible</th>
                  <th className="table-head px-3 py-2">Unité</th>
                  <th className="table-head px-3 py-2">Ancienneté grade</th>
                  <th className="table-head px-3 py-2">Éval. moyenne</th>
                  <th className="table-head px-3 py-2">Conditions</th>
                  <th className="table-head px-3 py-2">Quota</th>
                  <th className="table-head px-3 py-2"></th>
                </tr>
              </thead>
              <tbody>
                {filteredEligible.map((e) => (
                  <tr key={e.person_id} className="border-b border-slate-100 hover:bg-slate-50">
                    <td className="px-3 py-2">
                      <button className="text-navy-700 font-medium hover:underline"
                        onClick={() => navigate(`/personnel/${e.person_id}`)}>
                        {e.name}
                      </button>
                      <div className="text-[10.5px] text-slate-400 font-mono">{e.matricule}</div>
                    </td>
                    <td className="px-3 py-2 text-[12px]">{e.current_rank_label}</td>
                    <td className="px-3 py-2 text-[12px] text-khaki-700 font-medium">{e.target_rank_label}</td>
                    <td className="px-3 py-2 text-[11.5px] text-slate-500">{e.unit ?? "—"}</td>
                    <td className="px-3 py-2 text-[12px]">{e.grade_years} ans</td>
                    <td className="px-3 py-2 text-[12px]">
                      {e.avg_evaluation !== null ? `${e.avg_evaluation}/20` : "—"}
                    </td>
                    <td className="px-3 py-2">
                      {e.eligible ? (
                        <span className="badge bg-khaki-100 text-khaki-800">Réunies</span>
                      ) : (
                        <span className="text-[10.5px] text-red-500 block max-w-[220px]"
                          title={e.blockers.join(" ; ")}>
                          {e.blockers[0]}
                          {e.blockers.length > 1 && ` (+${e.blockers.length - 1})`}
                        </span>
                      )}
                    </td>
                    <td className="px-3 py-2 text-[12px] tabular-nums">{e.quota_remaining}</td>
                    <td className="px-3 py-2">
                      <div className="flex gap-1.5">
                        <button className="btn-primary !py-1 !px-2 text-[11px]"
                          disabled={!e.eligible} onClick={() => propose(e.person_id)}>
                          Proposer
                        </button>
                        <button className="btn-secondary !py-1 !px-2 text-[11px]"
                          disabled={!e.eligible}
                          onClick={() => setScheduleFor({ personId: e.person_id, name: e.name })}>
                          <CalendarClock className="w-3 h-3" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {filteredEligible.length === 0 && <EmptyState message="Aucun militaire dans cette vue." />}
          </div>
        </div>
      )}

      {tab === "pending" && (
        <div className="card">
          <div className="divide-y divide-slate-100">
            {pending.map((r) => (
              <div key={r.id} className="flex items-center justify-between px-5 py-3">
                <div>
                  <div className="text-[13px] font-medium text-slate-700">{r.person_name}</div>
                  <div className="text-[11.5px] text-slate-500">
                    {rankLabel(r.from_rank)} → <span className="text-khaki-700 font-medium">{rankLabel(r.to_rank)}</span>
                    {" · "}proposée le {formatDate(r.request_date)}
                  </div>
                </div>
                <div className="flex gap-2">
                  <button className="btn-khaki !py-1" onClick={() => decide(r.id, "validee")}>
                    <Check className="w-3.5 h-3.5" /> Valider
                  </button>
                  <button className="btn-danger !py-1" onClick={() => decide(r.id, "refusee")}>
                    <X className="w-3.5 h-3.5" /> Refuser
                  </button>
                </div>
              </div>
            ))}
            {pending.length === 0 && <EmptyState message="Aucune promotion en attente de décision." />}
          </div>
        </div>
      )}

      {tab === "scheduled" && (
        <div className="card">
          <div className="divide-y divide-slate-100">
            {scheduled.map((r) => (
              <div key={r.id} className="flex items-center justify-between px-5 py-3">
                <div>
                  <div className="text-[13px] font-medium text-slate-700">{r.person_name}</div>
                  <div className="text-[11.5px] text-slate-500">
                    {rankLabel(r.from_rank)} → {rankLabel(r.to_rank)} · effective le {formatDate(r.scheduled_date)}
                  </div>
                </div>
                <PromoBadge status={r.status} />
              </div>
            ))}
            {scheduled.length === 0 && <EmptyState message="Aucune promotion programmée." />}
          </div>
        </div>
      )}

      {tab === "history" && (
        <div className="card">
          <div className="divide-y divide-slate-100">
            {history.map((r) => (
              <div key={r.id} className="flex items-center justify-between px-5 py-3">
                <div>
                  <div className="text-[13px] text-slate-700">{r.person_name}</div>
                  <div className="text-[11.5px] text-slate-500">
                    {rankLabel(r.from_rank)} → {rankLabel(r.to_rank)} · décision le {formatDate(r.decision_date)}
                  </div>
                </div>
                <PromoBadge status={r.status} />
              </div>
            ))}
            {history.length === 0 && <EmptyState message="Historique vide." />}
          </div>
        </div>
      )}

      <Modal open={scheduleFor !== null} title="Programmer une promotion"
        onClose={() => setScheduleFor(null)}>
        <p className="text-[12.5px] text-slate-600 mb-4">
          Promotion de <strong>{scheduleFor?.name}</strong> : validez aujourd'hui, l'avancement
          prendra effet automatiquement à la date choisie lors de la simulation.
        </p>
        <Field label="Date d'effet">
          <input type="date" className="input w-full" value={scheduleDate}
            onChange={(e) => setScheduleDate(e.target.value)} />
        </Field>
        <div className="flex justify-end gap-2 mt-5">
          <button className="btn-secondary" onClick={() => setScheduleFor(null)}>Annuler</button>
          <button className="btn-primary" onClick={schedule}>Programmer</button>
        </div>
      </Modal>
    </div>
  );
};

export default Promotions;
