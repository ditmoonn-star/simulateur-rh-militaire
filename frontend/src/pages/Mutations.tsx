import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Check, X, CalendarClock, Plus } from "lucide-react";
import { api } from "../api/client";
import type { MutationRequest, UnitNode, Person } from "../types";
import { PageHeader, MutBadge, Modal, Field, EmptyState, formatDate } from "../components/ui";
import { useToast } from "../context/ToastContext";

const TABS = [
  { id: "pending", label: "Demandes en attente" },
  { id: "scheduled", label: "Programmées" },
  { id: "history", label: "Historique" },
];

const Mutations: React.FC = () => {
  const navigate = useNavigate();
  const { notify } = useToast();
  const [tab, setTab] = useState("pending");
  const [requests, setRequests] = useState<MutationRequest[]>([]);
  const [unitsFlat, setUnitsFlat] = useState<{ id: number; name: string }[]>([]);
  const [createOpen, setCreateOpen] = useState(false);
  const [scheduleFor, setScheduleFor] = useState<MutationRequest | null>(null);
  const [scheduleDate, setScheduleDate] = useState("");

  const [selectedPeople, setSelectedPeople] = useState<number[]>([]);
  const [peopleSearch, setPeopleSearch] = useState("");
  const [peopleOptions, setPeopleOptions] = useState<Person[]>([]);
  const [toUnit, setToUnit] = useState("");
  const [reason, setReason] = useState("");
  const [scheduledDate, setScheduledDate] = useState("");

  const load = useCallback(() => {
    api.get<MutationRequest[]>("/mutations").then(setRequests).catch(() => {});
  }, []);

  useEffect(() => {
    load();
    api.get<UnitNode[]>("/units/tree").then((tree) => {
      const flat: { id: number; name: string }[] = [];
      const walk = (nodes: UnitNode[]) => {
        for (const n of nodes) {
          flat.push({ id: n.id, name: n.name });
          walk(n.children);
        }
      };
      walk(tree);
      setUnitsFlat(flat);
    });
    api.get<Person[]>("/personnel?limit=2000").then(setPeopleOptions);
  }, [load]);

  const pending = requests.filter((r) => r.status === "en_attente");
  const scheduled = requests.filter((r) => r.status === "programmee");
  const history = requests.filter((r) => r.status === "executee" || r.status === "refusee");

  const unitName = (id: number | null) =>
    unitsFlat.find((u) => u.id === id)?.name ?? (id ? `Unité #${id}` : "—");

  const togglePerson = (id: number) => {
    setSelectedPeople((prev) =>
      prev.includes(id) ? prev.filter((p) => p !== id) : [...prev, id]);
  };

  const submitMutation = async () => {
    try {
      await api.post("/mutations", {
        person_ids: selectedPeople,
        to_unit_id: Number(toUnit),
        reason,
        scheduled_date: scheduledDate || null,
      });
      notify(`${selectedPeople.length} mutation(s) enregistrée(s).`);
      setCreateOpen(false);
      setSelectedPeople([]);
      setToUnit("");
      setReason("");
      setScheduledDate("");
      load();
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const decide = async (requestId: number, decision: string) => {
    try {
      await api.post(`/mutations/${requestId}/decision`, { decision, comment: "" });
      notify(decision === "validee" ? "Mutation exécutée." : decision === "refusee" ? "Mutation refusée." : "Mutation programmée.");
      load();
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const schedule = async () => {
    if (!scheduleFor) return;
    try {
      await api.post(`/mutations/${scheduleFor.id}/decision`, {
        decision: "programmee",
        scheduled_date: scheduleDate || null,
      });
      notify("Mutation programmée.");
      setScheduleFor(null);
      load();
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const filteredPeople = peopleOptions.filter((p) => {
    if (!peopleSearch) return true;
    const q = peopleSearch.toLowerCase();
    return p.last_name.toLowerCase().includes(q) || p.first_name.toLowerCase().includes(q)
      || p.matricule.toLowerCase().includes(q);
  });

  return (
    <div className="max-w-[1300px] mx-auto">
      <PageHeader
        title="Gestion des mutations"
        subtitle="Changements d'affectation : demandes, validation hiérarchique, exécution programmée"
        actions={
          <button className="btn-primary" onClick={() => setCreateOpen(true)}>
            <Plus className="w-3.5 h-3.5" /> Nouvelle mutation
          </button>
        }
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

      {tab === "pending" && (
        <div className="card">
          <div className="divide-y divide-slate-100">
            {pending.map((r) => (
              <div key={r.id} className="flex items-center justify-between px-5 py-3">
                <div>
                  <button className="text-[13px] font-medium text-navy-700 hover:underline"
                    onClick={() => navigate(`/personnel/${r.person_id}`)}>
                    {r.person_name}
                  </button>
                  <div className="text-[11.5px] text-slate-500">
                    {unitName(r.from_unit_id)} → <strong>{unitName(r.to_unit_id)}</strong>
                    {r.reason && ` · ${r.reason}`}
                    {" · "}demandée le {formatDate(r.request_date)}
                  </div>
                </div>
                <div className="flex gap-2">
                  <button className="btn-khaki !py-1" onClick={() => decide(r.id, "validee")}>
                    <Check className="w-3.5 h-3.5" /> Valider et exécuter
                  </button>
                  <button className="btn-secondary !py-1" onClick={() => setScheduleFor(r)}>
                    <CalendarClock className="w-3.5 h-3.5" /> Programmer
                  </button>
                  <button className="btn-danger !py-1" onClick={() => decide(r.id, "refusee")}>
                    <X className="w-3.5 h-3.5" /> Refuser
                  </button>
                </div>
              </div>
            ))}
            {pending.length === 0 && <EmptyState message="Aucune mutation en attente." />}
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
                    {unitName(r.from_unit_id)} → {unitName(r.to_unit_id)} · effet le {formatDate(r.scheduled_date)}
                  </div>
                </div>
                <MutBadge status={r.status} />
              </div>
            ))}
            {scheduled.length === 0 && <EmptyState message="Aucune mutation programmée." />}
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
                    {unitName(r.from_unit_id)} → {unitName(r.to_unit_id)} · décision le {formatDate(r.decision_date)}
                  </div>
                </div>
                <MutBadge status={r.status} />
              </div>
            ))}
            {history.length === 0 && <EmptyState message="Historique vide." />}
          </div>
        </div>
      )}

      <Modal open={createOpen} title="Nouvelle mutation" width="max-w-2xl"
        onClose={() => setCreateOpen(false)}>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <Field label={`Militaires sélectionnés (${selectedPeople.length})`}>
              <input className="input w-full mb-2" placeholder="Rechercher…"
                value={peopleSearch} onChange={(e) => setPeopleSearch(e.target.value)} />
              <div className="border border-slate-200 rounded h-64 overflow-y-auto">
                {filteredPeople.map((p) => (
                  <label key={p.id}
                    className="flex items-center gap-2 px-3 py-1.5 hover:bg-slate-50 cursor-pointer text-[12px]">
                    <input type="checkbox" checked={selectedPeople.includes(p.id)}
                      onChange={() => togglePerson(p.id)} />
                    <span>{p.last_name} {p.first_name}</span>
                    <span className="text-slate-400 text-[10.5px] ml-auto">
                      {p.rank_code} · {p.unit_name ?? "—"}
                    </span>
                  </label>
                ))}
              </div>
            </Field>
          </div>
          <div className="space-y-3">
            <Field label="Unité de destination">
              <select className="input w-full" value={toUnit} onChange={(e) => setToUnit(e.target.value)}>
                <option value="">Sélectionner…</option>
                {unitsFlat.map((u) => (
                  <option key={u.id} value={u.id}>{u.name}</option>
                ))}
              </select>
            </Field>
            <Field label="Motif">
              <input className="input w-full" value={reason} onChange={(e) => setReason(e.target.value)} />
            </Field>
            <Field label="Programmer pour le (optionnel)">
              <input type="date" className="input w-full" value={scheduledDate}
                onChange={(e) => setScheduledDate(e.target.value)} />
            </Field>
            <div className="bg-amber-50 border border-amber-200 rounded px-3 py-2 text-[11.5px] text-amber-700">
              Toute mutation est soumise à validation. Un militaire qui commande une unité
              quittera automatiquement son poste de commandement.
            </div>
          </div>
        </div>
        <div className="flex justify-end gap-2 mt-5">
          <button className="btn-secondary" onClick={() => setCreateOpen(false)}>Annuler</button>
          <button className="btn-primary" onClick={submitMutation}
            disabled={selectedPeople.length === 0 || !toUnit}>
            Enregistrer ({selectedPeople.length})
          </button>
        </div>
      </Modal>

      <Modal open={scheduleFor !== null} title="Programmer la mutation" onClose={() => setScheduleFor(null)}>
        <p className="text-[12.5px] text-slate-600 mb-4">
          Mutation de <strong>{scheduleFor?.person_name}</strong> : le militaire passera en
          situation « en mutation » et le transfert s'effectuera automatiquement à la date choisie.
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

export default Mutations;
