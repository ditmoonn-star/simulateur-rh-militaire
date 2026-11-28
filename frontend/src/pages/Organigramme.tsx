import React, { useCallback, useEffect, useState } from "react";
import { ChevronDown, ChevronRight, Users, MapPin, Crown, Repeat } from "lucide-react";
import { api } from "../api/client";
import type { UnitNode, UnitDetail, Person } from "../types";
import { UNIT_TYPE_LABELS, STATUS_LABELS } from "../types";
import { Modal, Field, Badge, PageHeader } from "../components/ui";
import { useToast } from "../context/ToastContext";

const TYPE_TONES: Record<string, string> = {
  etat_major: "bg-navy-700 text-white",
  regiment: "bg-navy-600 text-white",
  bataillon: "bg-navy-500 text-white",
  compagnie: "bg-khaki-600 text-white",
  section: "bg-khaki-500 text-white",
  groupe: "bg-slate-400 text-white",
};

const UnitRow: React.FC<{
  unit: UnitNode;
  depth: number;
  expanded: Set<number>;
  toggle: (id: number) => void;
  selectedId: number | null;
  select: (unit: UnitNode) => void;
  moveTarget: number | null;
  onMoveHere: (unitId: number) => void;
}> = ({ unit, depth, expanded, toggle, selectedId, select, moveTarget, onMoveHere }) => {
  const isOpen = expanded.has(unit.id);
  const hasChildren = unit.children.length > 0;
  const ratio = unit.theoretical_strength > 0
    ? Math.min(100, (unit.real_strength / unit.theoretical_strength) * 100)
    : 0;
  return (
    <div>
      <div
        className={`flex items-center gap-2 py-1.5 pr-3 cursor-pointer hover:bg-navy-50 rounded
          ${selectedId === unit.id ? "bg-navy-50 ring-1 ring-navy-200" : ""}`}
        style={{ paddingLeft: depth * 22 + 8 }}
        onClick={() => select(unit)}
      >
        <button
          onClick={(e) => { e.stopPropagation(); toggle(unit.id); }}
          className={`p-0.5 text-slate-400 ${hasChildren ? "hover:text-navy-700" : "invisible"}`}
        >
          {isOpen ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
        </button>
        <span className={`badge ${TYPE_TONES[unit.unit_type]}`}>{UNIT_TYPE_LABELS[unit.unit_type]}</span>
        <span className="text-[12.5px] font-medium text-slate-700">{unit.name}</span>
        {unit.commander && (
          <span className="text-[11px] text-slate-400 hidden xl:inline">— {unit.commander.rank} {unit.commander.name}</span>
        )}
        <span className="flex-1" />
        <div className="flex items-center gap-2 w-32">
          <div className="h-1.5 flex-1 bg-slate-100 rounded-full overflow-hidden">
            <div className={`h-full rounded-full ${ratio < 60 ? "bg-red-400" : ratio < 90 ? "bg-amber-400" : "bg-khaki-500"}`}
              style={{ width: `${ratio}%` }} />
          </div>
          <span className="text-[11px] text-slate-500 tabular-nums w-14 text-right">
            {unit.real_strength}/{unit.theoretical_strength}
          </span>
        </div>
        {moveTarget !== null && moveTarget !== unit.id && (
          <button
            className="btn-khaki !py-0.5 !px-2 text-[10.5px]"
            onClick={(e) => { e.stopPropagation(); onMoveHere(unit.id); }}
          >
            Déplacer ici
          </button>
        )}
      </div>
      {isOpen && hasChildren && (
        <div>
          {unit.children.map((child) => (
            <UnitRow key={child.id} unit={child} depth={depth + 1} expanded={expanded}
              toggle={toggle} selectedId={selectedId} select={select}
              moveTarget={moveTarget} onMoveHere={onMoveHere} />
          ))}
        </div>
      )}
    </div>
  );
};

const Organigramme: React.FC = () => {
  const { notify } = useToast();
  const [tree, setTree] = useState<UnitNode[]>([]);
  const [expanded, setExpanded] = useState<Set<number>>(new Set());
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<UnitDetail | null>(null);
  const [moveTarget, setMoveTarget] = useState<number | null>(null);
  const [movePerson, setMovePerson] = useState<Person | null>(null);
  const [createOpen, setCreateOpen] = useState(false);
  const [newName, setNewName] = useState("");
  const [newType, setNewType] = useState("compagnie");
  const [newStrength, setNewStrength] = useState("100");
  const initExpanded = React.useRef(false);

  const load = useCallback(() => {
    api.get<UnitNode[]>("/units/tree").then((t) => {
      setTree(t);
      const root = t[0];
      if (!initExpanded.current && t.length > 0) {
        initExpanded.current = true;
        const ids = new Set<number>();
        const walk = (nodes: UnitNode[], level: number) => {
          for (const n of nodes) {
            if (level <= 2) ids.add(n.id);
            walk(n.children, level + 1);
          }
        };
        walk(t, 0);
        setExpanded(ids);
        if (root) setSelectedId(root.id);
      }
    });
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const loadDetail = useCallback((unitId: number) => {
    api.get<UnitDetail>(`/units/${unitId}`).then(setDetail).catch(() => {});
  }, []);

  useEffect(() => {
    if (selectedId !== null) loadDetail(selectedId);
  }, [selectedId, loadDetail]);

  const toggle = (id: number) => {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const startMove = async (personId: number) => {
    const person = await api.get<Person[]>(`/personnel?limit=2000`).then(
      (people) => people.find((p) => p.id === personId) ?? null);
    setMovePerson(person);
    setMoveTarget(person?.unit_id ?? null);
  };

  const onMoveHere = async (unitId: number) => {
    if (!movePerson) return;
    try {
      await api.post(`/personnel/${movePerson.id}/transfer?to_unit_id=${unitId}`);
      notify(`${movePerson.last_name} ${movePerson.first_name} muté(e) avec succès.`);
    } catch (e: any) {
      notify(e.message, "error");
    }
    setMovePerson(null);
    setMoveTarget(null);
    load();
    if (selectedId !== null) loadDetail(selectedId);
  };

  const relievePosition = async (positionId: number) => {
    try {
      await api.post(`/positions/${positionId}/relieve`);
      notify("Titulaire relevé de ses fonctions.");
      if (selectedId !== null) loadDetail(selectedId);
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const createUnit = async () => {
    if (!selectedId) return;
    try {
      await api.post("/units", {
        name: newName,
        unit_type: newType,
        parent_id: selectedId,
        theoretical_strength: Number(newStrength) || 0,
      });
      notify(`Unité « ${newName} » créée.`);
      setCreateOpen(false);
      setNewName("");
      setExpanded((prev) => new Set([...prev, selectedId]));
      load();
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const findNode = (nodes: UnitNode[], id: number): UnitNode | null => {
    for (const n of nodes) {
      if (n.id === id) return n;
      const found = findNode(n.children, id);
      if (found) return found;
    }
    return null;
  };

  const selectedNode = selectedId !== null ? findNode(tree, selectedId) : null;

  return (
    <div className="max-w-[1500px] mx-auto">
      <PageHeader
        title="Organigramme"
        subtitle="Structure hiérarchique interactive — cliquez pour explorer, déplacez les militaires"
        actions={
          <button className="btn-primary" onClick={() => setCreateOpen(true)} disabled={!selectedNode}>
            Créer une sous-unité
          </button>
        }
      />

      <div className="grid grid-cols-[1fr_420px] gap-4 items-start">
        <div className="card p-3 overflow-auto max-h-[calc(100vh-190px)]">
          {tree.length === 0 && <div className="text-center text-slate-400 py-10">Chargement…</div>}
          {tree.map((unit) => (
            <UnitRow key={unit.id} unit={unit} depth={0} expanded={expanded} toggle={toggle}
              selectedId={selectedId} select={(u) => setSelectedId(u.id)}
              moveTarget={moveTarget} onMoveHere={onMoveHere} />
          ))}
        </div>

        <div className="card p-4 max-h-[calc(100vh-190px)] overflow-y-auto">
          {!detail && <div className="text-slate-400 text-center py-10">Sélectionnez une unité.</div>}
          {detail && (
            <div>
              <div className="flex items-center gap-2 mb-1">
                <span className={`badge ${TYPE_TONES[detail.unit_type]}`}>
                  {UNIT_TYPE_LABELS[detail.unit_type]}
                </span>
                <h2 className="text-[15px] font-semibold text-navy-800">{detail.name}</h2>
              </div>
              <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[11.5px] text-slate-500 mb-4">
                <span className="inline-flex items-center gap-1"><MapPin className="w-3 h-3" />{detail.garrison || "—"}</span>
                <span className="inline-flex items-center gap-1"><Users className="w-3 h-3" />
                  {detail.real_strength} présent(s) / {detail.theoretical_strength} théorique(s)
                </span>
                <span>Dont subordonnés : {detail.real_strength_recursive}</span>
              </div>

              {detail.commander ? (
                <div className="bg-navy-50 border border-navy-100 rounded px-3 py-2.5 mb-4 flex items-center gap-2">
                  <Crown className="w-4 h-4 text-navy-500" />
                  <span className="text-[12.5px]">
                    <strong>{detail.commander.rank} {detail.commander.name}</strong> — commandant de l'unité
                  </span>
                </div>
              ) : (
                <div className="bg-red-50 border border-red-100 rounded px-3 py-2.5 mb-4 text-[12.5px] text-red-600">
                  Aucun commandant désigné — poste de commandement vacant.
                </div>
              )}

              <div className="card-title mb-2">Postes de l'unité</div>
              <div className="space-y-1.5 mb-4">
                {detail.positions.map((pos) => (
                  <div key={pos.id} className="flex items-center justify-between bg-slate-50 rounded px-3 py-2">
                    <div>
                      <div className="text-[12px] font-medium text-slate-700">{pos.title}</div>
                      <div className="text-[10.5px] text-slate-400">
                        Grade minimal : niveau {pos.min_rank_level}
                        {pos.is_command && " · poste de commandement"}
                      </div>
                    </div>
                    {pos.holder_id ? (
                      <button className="btn-danger !py-1 !px-2 text-[10.5px]"
                        onClick={() => relievePosition(pos.id)}>
                        Relever
                      </button>
                    ) : (
                      <Badge tone="bg-red-100 text-red-600">Vacant</Badge>
                    )}
                  </div>
                ))}
                {detail.positions.length === 0 && (
                  <div className="text-[11.5px] text-slate-400">Aucun poste défini.</div>
                )}
              </div>

              <div className="card-title mb-2">Personnel affecté ({detail.members.length})</div>
              <table className="w-full mb-4">
                <thead>
                  <tr className="border-b border-slate-200">
                    <th className="table-head py-1.5">Nom</th>
                    <th className="table-head">Grade</th>
                    <th className="table-head">Situation</th>
                    <th className="table-head"></th>
                  </tr>
                </thead>
                <tbody>
                  {detail.members.map((m) => (
                    <tr key={m.id} className="border-b border-slate-50">
                      <td className="py-1.5 text-[12px]">{m.name}</td>
                      <td className="text-[11.5px] text-slate-600">{m.rank}</td>
                      <td className="text-[11px]">{STATUS_LABELS[m.status] ?? m.status}</td>
                      <td>
                        <button className="btn-secondary !py-0.5 !px-1.5 text-[10.5px]"
                          title="Déplacer vers une autre unité"
                          onClick={() => startMove(m.id)}>
                          <Repeat className="w-3 h-3" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>

              <div className="card-title mb-2">Historique administratif</div>
              <div className="space-y-1">
                {detail.journal.map((j, idx) => (
                  <div key={idx} className="text-[11px] text-slate-500">
                    <span className="text-slate-400">{j.entry_date}</span> — {j.message}
                  </div>
                ))}
                {detail.journal.length === 0 && <div className="text-[11.5px] text-slate-400">Aucun événement.</div>}
              </div>
            </div>
          )}
        </div>
      </div>

      <Modal open={createOpen} title="Créer une sous-unité" onClose={() => setCreateOpen(false)}>
        <p className="text-[12.5px] text-slate-600 mb-3">
          Unité mère : <strong>{selectedNode?.name}</strong>
        </p>
        <div className="grid grid-cols-2 gap-3">
          <div className="col-span-2">
            <Field label="Désignation">
              <input className="input w-full" value={newName} onChange={(e) => setNewName(e.target.value)}
                placeholder="ex. 4e Compagnie" />
            </Field>
          </div>
          <Field label="Type">
            <select className="input w-full" value={newType} onChange={(e) => setNewType(e.target.value)}>
              {Object.entries(UNIT_TYPE_LABELS).map(([code, label]) => (
                <option key={code} value={code}>{label}</option>
              ))}
            </select>
          </Field>
          <Field label="Effectif théorique">
            <input type="number" className="input w-full" value={newStrength}
              onChange={(e) => setNewStrength(e.target.value)} min="0" />
          </Field>
        </div>
        <div className="flex justify-end gap-2 mt-5">
          <button className="btn-secondary" onClick={() => setCreateOpen(false)}>Annuler</button>
          <button className="btn-primary" onClick={createUnit} disabled={!newName}>Créer</button>
        </div>
      </Modal>

      <Modal open={movePerson !== null} title="Déplacer un militaire"
        onClose={() => { setMovePerson(null); setMoveTarget(null); }}>
        <p className="text-[12.5px] text-slate-600">
          Déplacement de <strong>{movePerson?.last_name} {movePerson?.first_name}</strong>.
          Sélectionnez <strong>« Déplacer ici »</strong> sur l'unité de destination dans
          l'organigramme à gauche. Le militaire quittera automatiquement son poste actuel
          si l'unité change.
        </p>
      </Modal>
    </div>
  );
};

export default Organigramme;
