import React, { useCallback, useEffect, useState } from "react";
import { UserPlus, GraduationCap, Check, Users } from "lucide-react";
import { api } from "../api/client";
import type { Person, RankDef, TrainingDef, UnitNode } from "../types";
import { PageHeader, Modal, Field, EmptyState, Badge, formatDate } from "../components/ui";
import { useToast } from "../context/ToastContext";

interface Candidate {
  id: number;
  matricule: string;
  name: string;
  birth_date: string;
  branch: string;
  specialty: string;
  age: number;
}

interface Enrollment {
  id: number;
  person_id: number;
  person_name: string;
  training_name: string;
  start_date: string;
  end_date: string;
  status: string;
}

const TABS = [
  { id: "candidates", label: "Recrues disponibles" },
  { id: "training", label: "Formations en cours" },
  { id: "catalog", label: "Catalogue des formations" },
];

const Recrutement: React.FC = () => {
  const { notify } = useToast();
  const [tab, setTab] = useState("candidates");
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [enrollments, setEnrollments] = useState<Enrollment[]>([]);
  const [trainings, setTrainings] = useState<TrainingDef[]>([]);
  const [ranks, setRanks] = useState<RankDef[]>([]);
  const [unitsFlat, setUnitsFlat] = useState<{ id: number; name: string }[]>([]);

  const [incorporateFor, setIncorporateFor] = useState<Candidate | null>(null);
  const [incUnit, setIncUnit] = useState("");
  const [incRank, setIncRank] = useState("soldat");
  const [incSpecialty, setIncSpecialty] = useState("");
  const [incDate, setIncDate] = useState(new Date().toISOString().slice(0, 10));
  const [incTraining, setIncTraining] = useState("");

  const [createTrainingOpen, setCreateTrainingOpen] = useState(false);
  const [tName, setTName] = useState("");
  const [tSpecialty, setTSpecialty] = useState("");
  const [tDays, setTDays] = useState("45");
  const [tDescription, setTDescription] = useState("");

  const load = useCallback(() => {
    api.get<Candidate[]>("/recruitment/candidates").then(setCandidates);
    api.get<Enrollment[]>("/recruitment/enrollments").then(setEnrollments).catch(() => {});
    api.get<TrainingDef[]>("/recruitment/trainings").then(setTrainings);
  }, []);

  useEffect(() => {
    load();
    api.get<RankDef[]>("/ranks").then(setRanks);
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
  }, [load]);

  const openIncorporate = (candidate: Candidate) => {
    setIncorporateFor(candidate);
    setIncUnit("");
    setIncRank("soldat");
    setIncSpecialty(candidate.specialty);
    setIncTraining("");
  };

  const incorporate = async () => {
    if (!incorporateFor || !incUnit) return;
    try {
      await api.post("/recruitment/incorporate", {
        candidate_id: incorporateFor.id,
        unit_id: Number(incUnit),
        rank_code: incRank,
        incorporation_date: incDate,
        specialty: incSpecialty || null,
        training_id: incTraining ? Number(incTraining) : null,
      });
      notify(`${incorporateFor.name} incorporé(e) avec succès.`);
      setIncorporateFor(null);
      load();
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const generate = async () => {
    try {
      const result = await api.post<{ created: number }>("/recruitment/generate?count=6");
      notify(`${result.created} nouvelle(s) recrue(s) générée(s).`);
      load();
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const validateTraining = async (enrollmentId: number) => {
    try {
      await api.post(`/recruitment/enrollments/${enrollmentId}/validate`);
      notify("Formation validée — le militaire réintègre les effectifs.");
      load();
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const createTraining = async () => {
    try {
      await api.post("/recruitment/trainings", {
        name: tName, specialty: tSpecialty,
        duration_days: Number(tDays) || 30, description: tDescription,
      });
      notify("Formation ajoutée au catalogue.");
      setCreateTrainingOpen(false);
      setTName("");
      setTSpecialty("");
      setTDays("45");
      setTDescription("");
      load();
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const initialRanks = ranks.filter((r) => ["MR", "SO"].includes(r.category));

  return (
    <div className="max-w-[1300px] mx-auto">
      <PageHeader
        title="Recrutement et formation"
        subtitle="Incorporation des recrues, affectation initiale, suivi des formations"
        actions={
          <button className="btn-primary" onClick={generate}>
            <UserPlus className="w-3.5 h-3.5" /> Générer des candidatures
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
            {t.id === "candidates" && candidates.length > 0 && (
              <span className="ml-1.5 badge bg-khaki-100 text-khaki-800">{candidates.length}</span>
            )}
          </button>
        ))}
      </div>

      {tab === "candidates" && (
        <div className="card overflow-x-auto">
          <table className="w-full">
            <thead className="bg-slate-50 border-b border-slate-200">
              <tr>
                <th className="table-head px-3 py-2">Matricule</th>
                <th className="table-head px-3 py-2">Nom</th>
                <th className="table-head px-3 py-2">Âge</th>
                <th className="table-head px-3 py-2">Armée</th>
                <th className="table-head px-3 py-2">Spécialité</th>
                <th className="table-head px-3 py-2"></th>
              </tr>
            </thead>
            <tbody>
              {candidates.map((c) => (
                <tr key={c.id} className="border-b border-slate-100 hover:bg-slate-50">
                  <td className="px-3 py-2 font-mono text-[11.5px]">{c.matricule}</td>
                  <td className="px-3 py-2 text-[12.5px]">{c.name}</td>
                  <td className="px-3 py-2 text-[12px]">{c.age} ans</td>
                  <td className="px-3 py-2 text-[12px]">{c.branch}</td>
                  <td className="px-3 py-2 text-[12px]">{c.specialty}</td>
                  <td className="px-3 py-2">
                    <button className="btn-primary !py-1 !px-2.5 text-[11px]"
                      onClick={() => openIncorporate(c)}>
                      Incorporer
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {candidates.length === 0 && (
            <EmptyState message="Aucune recrue en attente d'affectation. Des candidatures arrivent chaque mois." />
          )}
        </div>
      )}

      {tab === "training" && (
        <div className="card">
          <div className="divide-y divide-slate-100">
            {enrollments.map((e) => (
              <div key={e.id} className="flex items-center justify-between px-5 py-3">
                <div>
                  <div className="text-[12.5px] font-medium text-slate-700">{e.person_name}</div>
                  <div className="text-[11.5px] text-slate-500">
                    {e.training_name} · {formatDate(e.start_date)} → {formatDate(e.end_date)}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Badge tone="bg-sky-100 text-sky-700">En cours</Badge>
                  <button className="btn-khaki !py-1 !px-2 text-[11px]"
                    onClick={() => validateTraining(e.id)}>
                    <Check className="w-3 h-3" /> Valider
                  </button>
                </div>
              </div>
            ))}
            {enrollments.length === 0 && <EmptyState message="Aucune formation en cours." />}
          </div>
        </div>
      )}

      {tab === "catalog" && (
        <div>
          <div className="mb-3">
            <button className="btn-secondary" onClick={() => setCreateTrainingOpen(true)}>
              <GraduationCap className="w-3.5 h-3.5" /> Ajouter une formation
            </button>
          </div>
          <div className="grid grid-cols-3 gap-3">
            {trainings.map((t) => (
              <div key={t.id} className="card p-4">
                <div className="text-[13px] font-medium text-navy-800">{t.name}</div>
                <div className="text-[11.5px] text-slate-500 mt-1">{t.description}</div>
                <div className="flex items-center gap-2 mt-3">
                  <Badge tone="bg-navy-50 text-navy-700">{t.specialty || "Transversal"}</Badge>
                  <Badge tone="bg-slate-100 text-slate-600">{t.duration_days} jours</Badge>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <Modal open={incorporateFor !== null} title="Incorporation d'une recrue"
        onClose={() => setIncorporateFor(null)}>
        <p className="text-[12.5px] text-slate-600 mb-4">
          Dossier de <strong>{incorporateFor?.name}</strong> ({incorporateFor?.matricule}) —
          {" "}{incorporateFor?.age} ans, {incorporateFor?.branch}
        </p>
        <div className="grid grid-cols-2 gap-3">
          <div className="col-span-2">
            <Field label="Unité d'affectation">
              <select className="input w-full" value={incUnit} onChange={(e) => setIncUnit(e.target.value)}>
                <option value="">Sélectionner…</option>
                {unitsFlat.map((u) => (
                  <option key={u.id} value={u.id}>{u.name}</option>
                ))}
              </select>
            </Field>
          </div>
          <Field label="Grade initial">
            <select className="input w-full" value={incRank} onChange={(e) => setIncRank(e.target.value)}>
              {initialRanks.map((r) => (
                <option key={r.code} value={r.code}>{r.labels["Terre"]}</option>
              ))}
            </select>
          </Field>
          <Field label="Spécialité">
            <input className="input w-full" value={incSpecialty}
              onChange={(e) => setIncSpecialty(e.target.value)} />
          </Field>
          <Field label="Date d'incorporation">
            <input type="date" className="input w-full" value={incDate}
              onChange={(e) => setIncDate(e.target.value)} />
          </Field>
          <Field label="Formation initiale (optionnel)">
            <select className="input w-full" value={incTraining} onChange={(e) => setIncTraining(e.target.value)}>
              <option value="">Aucune</option>
              {trainings.map((t) => (
                <option key={t.id} value={t.id}>{t.name}</option>
              ))}
            </select>
          </Field>
        </div>
        <div className="flex justify-end gap-2 mt-5">
          <button className="btn-secondary" onClick={() => setIncorporateFor(null)}>Annuler</button>
          <button className="btn-primary" onClick={incorporate} disabled={!incUnit}>
            <Users className="w-3.5 h-3.5" /> Incorporer
          </button>
        </div>
      </Modal>

      <Modal open={createTrainingOpen} title="Nouvelle formation" onClose={() => setCreateTrainingOpen(false)}>
        <div className="grid grid-cols-2 gap-3">
          <div className="col-span-2">
            <Field label="Intitulé">
              <input className="input w-full" value={tName} onChange={(e) => setTName(e.target.value)} />
            </Field>
          </div>
          <Field label="Spécialité">
            <input className="input w-full" value={tSpecialty} onChange={(e) => setTSpecialty(e.target.value)} />
          </Field>
          <Field label="Durée (jours)">
            <input type="number" className="input w-full" value={tDays} onChange={(e) => setTDays(e.target.value)} min="1" />
          </Field>
          <div className="col-span-2">
            <Field label="Description">
              <textarea className="input w-full h-16" value={tDescription}
                onChange={(e) => setTDescription(e.target.value)} />
            </Field>
          </div>
        </div>
        <div className="flex justify-end gap-2 mt-5">
          <button className="btn-secondary" onClick={() => setCreateTrainingOpen(false)}>Annuler</button>
          <button className="btn-primary" onClick={createTraining} disabled={!tName}>Créer</button>
        </div>
      </Modal>
    </div>
  );
};

export default Recrutement;
