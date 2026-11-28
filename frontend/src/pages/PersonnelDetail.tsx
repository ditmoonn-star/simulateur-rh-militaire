import React, { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, TrendingUp, Repeat, GraduationCap, Save } from "lucide-react";
import { api } from "../api/client";
import type { PersonDetail, RankDef, UnitNode, TrainingDef } from "../types";
import { STATUS_LABELS } from "../types";
import {
  PageHeader, StatusBadge, Modal, Field, formatDate, Badge,
} from "../components/ui";
import { useToast } from "../context/ToastContext";

const EVENT_TONES: Record<string, string> = {
  promotion: "bg-khaki-100 text-khaki-800",
  mutation: "bg-sky-100 text-sky-700",
  nomination: "bg-navy-100 text-navy-700",
  formation: "bg-purple-100 text-purple-700",
  decoration: "bg-amber-100 text-amber-700",
  evaluation: "bg-slate-100 text-slate-600",
  retraite: "bg-slate-100 text-slate-500",
};

const EVENT_LABELS: Record<string, string> = {
  promotion: "Promotion",
  mutation: "Mutation",
  nomination: "Nomination",
  relevage_fonction: "Relevage de fonction",
  formation: "Formation",
  decoration: "Décoration",
  evaluation: "Évaluation",
  incorporation: "Incorporation",
  retraite: "Retraite",
  modification_dossier: "Dossier",
  note_administrative: "Note administrative",
  disponibilite: "Disponibilité",
};

const TABS = [
  { id: "situation", label: "Situation militaire" },
  { id: "carriere", label: "Carrière" },
  { id: "evaluations", label: "Évaluations" },
  { id: "formations", label: "Formations" },
  { id: "admin", label: "Données administratives" },
];

const PersonnelDetail: React.FC = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { notify } = useToast();
  const [person, setPerson] = useState<PersonDetail | null>(null);
  const [ranks, setRanks] = useState<RankDef[]>([]);
  const [unitsFlat, setUnitsFlat] = useState<UnitNode[]>([]);
  const [trainings, setTrainings] = useState<TrainingDef[]>([]);
  const [tab, setTab] = useState("situation");

  const [promoOpen, setPromoOpen] = useState(false);
  const [promoSchedule, setPromoSchedule] = useState("");
  const [mutOpen, setMutOpen] = useState(false);
  const [mutUnit, setMutUnit] = useState("");
  const [mutReason, setMutReason] = useState("");
  const [trainOpen, setTrainOpen] = useState(false);
  const [trainChoice, setTrainChoice] = useState("");
  const [editOpen, setEditOpen] = useState(false);
  const [editStatus, setEditStatus] = useState("");
  const [editEmail, setEditEmail] = useState("");
  const [editPhone, setEditPhone] = useState("");
  const [editNotes, setEditNotes] = useState("");
  const [evalOpen, setEvalOpen] = useState(false);
  const [evalScore, setEvalScore] = useState("14");
  const [evalComment, setEvalComment] = useState("");

  const load = useCallback(() => {
    if (!id) return;
    api.get<PersonDetail>(`/personnel/${id}`).then(setPerson).catch((e) => notify(e.message, "error"));
  }, [id, notify]);

  useEffect(() => {
    load();
    api.get<RankDef[]>("/ranks").then(setRanks);
    api.get<UnitNode[]>("/units/tree").then((tree) => {
      const flat: UnitNode[] = [];
      const walk = (nodes: UnitNode[]) => {
        for (const n of nodes) {
          flat.push(n);
          walk(n.children);
        }
      };
      walk(tree);
      setUnitsFlat(flat);
    });
    api.get<TrainingDef[]>("/recruitment/trainings").then(setTrainings);
  }, [load]);

  if (!person) return <div className="text-slate-400 text-center py-20">Chargement du dossier…</div>;

  const currentRank = ranks.find((r) => r.code === person.rank_code);
  const rankLabel = currentRank?.labels["Terre"] ?? person.rank_code;
  const nextRank = ranks.find((r) => r.level === (currentRank?.level ?? 0) + 1);

  const proposePromotion = async () => {
    try {
      await api.post("/promotions", {
        person_id: person.id,
        scheduled_date: promoSchedule || null,
        comment: "Proposée depuis la fiche individuelle",
      });
      notify("Promotion proposée et enregistrée.");
      setPromoOpen(false);
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const proposeMutation = async () => {
    try {
      await api.post("/mutations", {
        person_ids: [person.id],
        to_unit_id: Number(mutUnit),
        reason: mutReason,
      });
      notify("Demande de mutation enregistrée (en attente de validation).");
      setMutOpen(false);
      setMutReason("");
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const enroll = async () => {
    try {
      await api.post(`/recruitment/enroll?person_id=${person.id}&training_id=${trainChoice}`);
      notify("Militaire inscrit en formation.");
      setTrainOpen(false);
      load();
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const saveEdit = async () => {
    try {
      await api.put(`/personnel/${person.id}`, {
        status: editStatus,
        email: editEmail,
        phone: editPhone,
        notes: editNotes,
      });
      notify("Dossier mis à jour.");
      setEditOpen(false);
      load();
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const saveEvaluation = async () => {
    try {
      await api.post(`/personnel/${person.id}/evaluations`, {
        eval_date: new Date().toISOString().slice(0, 10),
        score: Number(evalScore),
        evaluator: "Autorité d'emploi",
        comment: evalComment,
      });
      notify("Évaluation enregistrée.");
      setEvalOpen(false);
      load();
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const openEdit = () => {
    setEditStatus(person.status);
    setEditEmail(person.email);
    setEditPhone(person.phone);
    setEditNotes(person.notes);
    setEditOpen(true);
  };

  return (
    <div className="max-w-[1100px] mx-auto">
      <button onClick={() => navigate(-1)} className="btn-secondary mb-4">
        <ArrowLeft className="w-3.5 h-3.5" /> Retour
      </button>

      <div className="card p-5 mb-4">
        <div className="flex items-start justify-between">
          <div>
            <div className="flex items-center gap-2.5">
              <h1 className="text-[19px] font-semibold text-navy-800">
                {person.last_name.toUpperCase()} {person.first_name}
              </h1>
              <StatusBadge status={person.status} />
            </div>
            <div className="text-[13px] text-slate-500 mt-1">
              {rankLabel} — {person.position_title ?? "sans fonction"} · {person.unit_name ?? "sans unité"}
            </div>
            <div className="flex gap-4 mt-3 text-[12px] text-slate-600">
              <span>Matricule : <span className="font-mono">{person.matricule}</span></span>
              <span>Armée : {person.branch}</span>
              <span>Spécialité : {person.specialty}</span>
            </div>
          </div>
          <div className="grid grid-cols-3 gap-5 text-center">
            <div>
              <div className="card-title">Âge</div>
              <div className="text-[17px] font-semibold text-navy-800">{person.age} ans</div>
            </div>
            <div>
              <div className="card-title">Service</div>
              <div className="text-[17px] font-semibold text-navy-800">{person.years_of_service} ans</div>
            </div>
            <div>
              <div className="card-title">Dans le grade</div>
              <div className="text-[17px] font-semibold text-navy-800">{person.grade_seniority} ans</div>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap gap-2 mt-5 pt-4 border-t border-slate-100">
          <button className="btn-primary" onClick={() => setPromoOpen(true)}>
            <TrendingUp className="w-3.5 h-3.5" /> Proposer une promotion
          </button>
          <button className="btn-secondary" onClick={() => setMutOpen(true)}>
            <Repeat className="w-3.5 h-3.5" /> Demander une mutation
          </button>
          <button className="btn-secondary" onClick={() => setTrainOpen(true)}>
            <GraduationCap className="w-3.5 h-3.5" /> Envoyer en formation
          </button>
          <button className="btn-secondary" onClick={() => setEvalOpen(true)}>
            Ajouter une évaluation
          </button>
          <button className="btn-secondary" onClick={openEdit}>
            <Save className="w-3.5 h-3.5" /> Modifier le dossier
          </button>
        </div>
      </div>

      {person.superior && (
        <div className="card px-4 py-3 mb-4 text-[12.5px] text-slate-600">
          Supérieur hiérarchique direct :{" "}
          <button className="text-navy-600 font-medium hover:underline"
            onClick={() => navigate(`/personnel/${person.superior!.id}`)}>
            {person.superior.rank} {person.superior.name}
          </button>
        </div>
      )}

      <div className="flex gap-1 border-b border-slate-200 mb-4">
        {TABS.map((t) => (
          <button key={t.id}
            className={`px-4 py-2 text-[12.5px] font-medium border-b-2 -mb-px transition-colors ${
              tab === t.id ? "border-navy-600 text-navy-700" : "border-transparent text-slate-500 hover:text-slate-700"
            }`}
            onClick={() => setTab(t.id)}>
            {t.label}
          </button>
        ))}
      </div>

      {tab === "situation" && (
        <div className="card p-5 grid grid-cols-3 gap-x-6 gap-y-3 text-[12.5px]">
          <Field label="Grade actuel"><div className="py-1">{rankLabel}</div></Field>
          <Field label="Prise de grade"><div className="py-1">{formatDate(person.rank_date)}</div></Field>
          <Field label="Grade suivant possible">
            <div className="py-1">{nextRank?.labels["Terre"] ?? "Grade suprême"}</div>
          </Field>
          <Field label="Unité d'affectation"><div className="py-1">{person.unit_name ?? "—"}</div></Field>
          <Field label="Fonction"><div className="py-1">{person.position_title ?? "—"}</div></Field>
          <Field label="Prise de fonction"><div className="py-1">{formatDate(person.position_start_date)}</div></Field>
          <Field label="Date de naissance"><div className="py-1">{formatDate(person.birth_date)}</div></Field>
          <Field label="Date d'incorporation"><div className="py-1">{formatDate(person.incorporation_date)}</div></Field>
          <Field label="Situation administrative"><div className="py-1"><StatusBadge status={person.status} /></div></Field>
        </div>
      )}

      {tab === "carriere" && (
        <div className="card">
          <div className="divide-y divide-slate-100">
            {person.events.length === 0 && (
              <div className="text-slate-400 text-center py-8 text-[12.5px]">Aucun événement enregistré.</div>
            )}
            {person.events.map((event) => (
              <div key={event.id} className="flex items-start gap-3 px-5 py-3">
                <span className="text-[11.5px] text-slate-400 w-24 shrink-0 pt-0.5">{formatDate(event.event_date)}</span>
                <Badge tone={EVENT_TONES[event.event_type] ?? "bg-slate-100 text-slate-600"}>
                  {EVENT_LABELS[event.event_type] ?? event.event_type}
                </Badge>
                <div className="flex-1">
                  <div className="text-[12.5px] font-medium text-slate-700">{event.title}</div>
                  {event.description && <div className="text-[12px] text-slate-500">{event.description}</div>}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === "evaluations" && (
        <div className="card">
          <div className="divide-y divide-slate-100">
            {person.evaluations.length === 0 && (
              <div className="text-slate-400 text-center py-8 text-[12.5px]">Aucune évaluation enregistrée.</div>
            )}
            {person.evaluations.map((ev) => (
              <div key={ev.id} className="flex items-start gap-4 px-5 py-3">
                <div className={`text-[16px] font-semibold w-12 text-center rounded px-1.5 py-0.5 ${
                  ev.score >= 14 ? "bg-khaki-100 text-khaki-800" : ev.score >= 10 ? "bg-sky-100 text-sky-700" : "bg-red-100 text-red-600"
                }`}>
                  {ev.score}
                </div>
                <div className="flex-1">
                  <div className="text-[12.5px] text-slate-700">{ev.comment || "Sans commentaire"}</div>
                  <div className="text-[11px] text-slate-400 mt-0.5">
                    {formatDate(ev.eval_date)} — {ev.evaluator || "évaluateur non précisé"} · note sur 20
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === "formations" && (
        <div className="card">
          <div className="divide-y divide-slate-100">
            {person.trainings.length === 0 && (
              <div className="text-slate-400 text-center py-8 text-[12.5px]">Aucune formation enregistrée.</div>
            )}
            {person.trainings.map((t) => (
              <div key={t.id} className="flex items-center justify-between px-5 py-3">
                <div>
                  <div className="text-[12.5px] font-medium text-slate-700">{t.training_name}</div>
                  <div className="text-[11px] text-slate-400">
                    {formatDate(t.start_date)} → {formatDate(t.end_date)}
                  </div>
                </div>
                <Badge tone={t.status === "termine" ? "bg-khaki-100 text-khaki-800" : "bg-sky-100 text-sky-700"}>
                  {t.status === "termine" ? "Terminée" : "En cours"}
                </Badge>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === "admin" && (
        <div className="card p-5 grid grid-cols-2 gap-x-6 gap-y-3 text-[12.5px]">
          <Field label="Courriel"><div className="py-1">{person.email || "—"}</div></Field>
          <Field label="Téléphone"><div className="py-1">{person.phone || "—"}</div></Field>
          <Field label="Armée"><div className="py-1">{person.branch}</div></Field>
          <Field label="Spécialité"><div className="py-1">{person.specialty}</div></Field>
          <div className="col-span-2">
            <Field label="Observations"><div className="py-1 whitespace-pre-wrap">{person.notes || "—"}</div></Field>
          </div>
        </div>
      )}

      <Modal open={promoOpen} title="Proposer une promotion" onClose={() => setPromoOpen(false)}>
        <p className="text-[12.5px] text-slate-600 mb-4">
          Grade actuel : <strong>{rankLabel}</strong> — grade cible :{" "}
          <strong>{nextRank?.labels["Terre"] ?? "aucun"}</strong>. La proposition sera soumise
          à la vérification des conditions d'avancement.
        </p>
        <Field label="Programmer pour le (optionnel)">
          <input type="date" className="input w-full" value={promoSchedule}
            onChange={(e) => setPromoSchedule(e.target.value)} />
        </Field>
        <div className="flex justify-end gap-2 mt-5">
          <button className="btn-secondary" onClick={() => setPromoOpen(false)}>Annuler</button>
          <button className="btn-primary" onClick={proposePromotion} disabled={!nextRank}>Proposer</button>
        </div>
      </Modal>

      <Modal open={mutOpen} title="Demander une mutation" onClose={() => setMutOpen(false)}>
        <Field label="Unité de destination">
          <select className="input w-full" value={mutUnit} onChange={(e) => setMutUnit(e.target.value)}>
            <option value="">Sélectionner…</option>
            {unitsFlat.map((u) => (
              <option key={u.id} value={u.id}>{u.name}</option>
            ))}
          </select>
        </Field>
        <div className="mt-3">
          <Field label="Motif">
            <input className="input w-full" value={mutReason} onChange={(e) => setMutReason(e.target.value)}
              placeholder="Besoin de service, choix du militaire…" />
          </Field>
        </div>
        <div className="flex justify-end gap-2 mt-5">
          <button className="btn-secondary" onClick={() => setMutOpen(false)}>Annuler</button>
          <button className="btn-primary" onClick={proposeMutation} disabled={!mutUnit}>Enregistrer la demande</button>
        </div>
      </Modal>

      <Modal open={trainOpen} title="Envoyer en formation" onClose={() => setTrainOpen(false)}>
        <Field label="Formation">
          <select className="input w-full" value={trainChoice} onChange={(e) => setTrainChoice(e.target.value)}>
            <option value="">Sélectionner…</option>
            {trainings.map((t) => (
              <option key={t.id} value={t.id}>{t.name} ({t.duration_days} j)</option>
            ))}
          </select>
        </Field>
        <div className="flex justify-end gap-2 mt-5">
          <button className="btn-secondary" onClick={() => setTrainOpen(false)}>Annuler</button>
          <button className="btn-primary" onClick={enroll} disabled={!trainChoice}>Inscrire</button>
        </div>
      </Modal>

      <Modal open={evalOpen} title="Ajouter une évaluation professionnelle" onClose={() => setEvalOpen(false)}>
        <Field label={`Note sur 20 : ${evalScore}`}>
          <input type="range" min="0" max="20" step="0.5" value={evalScore}
            onChange={(e) => setEvalScore(e.target.value)} className="w-full" />
        </Field>
        <div className="mt-3">
          <Field label="Commentaire">
            <textarea className="input w-full h-20" value={evalComment}
              onChange={(e) => setEvalComment(e.target.value)} />
          </Field>
        </div>
        <div className="flex justify-end gap-2 mt-5">
          <button className="btn-secondary" onClick={() => setEvalOpen(false)}>Annuler</button>
          <button className="btn-primary" onClick={saveEvaluation}>Enregistrer</button>
        </div>
      </Modal>

      <Modal open={editOpen} title="Modifier le dossier administratif" onClose={() => setEditOpen(false)}>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Situation administrative">
            <select className="input w-full" value={editStatus} onChange={(e) => setEditStatus(e.target.value)}>
              {Object.entries(STATUS_LABELS).map(([code, label]) => (
                <option key={code} value={code}>{label}</option>
              ))}
            </select>
          </Field>
          <Field label="Téléphone">
            <input className="input w-full" value={editPhone} onChange={(e) => setEditPhone(e.target.value)} />
          </Field>
          <div className="col-span-2">
            <Field label="Courriel">
              <input className="input w-full" value={editEmail} onChange={(e) => setEditEmail(e.target.value)} />
            </Field>
          </div>
          <div className="col-span-2">
            <Field label="Observations">
              <textarea className="input w-full h-20" value={editNotes} onChange={(e) => setEditNotes(e.target.value)} />
            </Field>
          </div>
        </div>
        <div className="flex justify-end gap-2 mt-5">
          <button className="btn-secondary" onClick={() => setEditOpen(false)}>Annuler</button>
          <button className="btn-primary" onClick={saveEdit}>Enregistrer</button>
        </div>
      </Modal>
    </div>
  );
};

export default PersonnelDetail;
