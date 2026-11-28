import React, { useEffect, useState } from "react";
import { Download, Upload, Database, RotateCcw, Save, ShieldAlert } from "lucide-react";
import { api, downloadFile } from "../api/client";
import type { SettingsPayload, RankDef } from "../types";
import { PageHeader, Field, Badge } from "../components/ui";
import { useToast } from "../context/ToastContext";

const CATEGORY_LABELS: Record<string, string> = {
  MR: "Militaires du rang",
  SO: "Sous-officiers",
  OS: "Officiers subalternes",
  OSUP: "Officiers supérieurs",
  OG: "Officiers généraux",
};

const Parametres: React.FC = () => {
  const { notify } = useToast();
  const [settings, setSettings] = useState<SettingsPayload | null>(null);
  const [ranks, setRanks] = useState<RankDef[]>([]);
  const [backups, setBackups] = useState<string[]>([]);
  const [saving, setSaving] = useState(false);

  const load = () => {
    api.get<SettingsPayload>("/settings").then(setSettings).catch((e) => notify(e.message, "error"));
    api.get<string[]>("/backup/list").then(setBackups).catch(() => {});
  };

  useEffect(() => {
    load();
    api.get<RankDef[]>("/ranks").then(setRanks);
  }, []);

  if (!settings) return <div className="text-slate-400 text-center py-20">Chargement…</div>;

  const updateRule = (path: string[], value: any) => {
    setSettings((prev) => {
      if (!prev) return prev;
      const next = JSON.parse(JSON.stringify(prev));
      let obj = next;
      for (const key of path.slice(0, -1)) obj = obj[key];
      obj[path[path.length - 1]] = value;
      return next;
    });
  };

  const save = async () => {
    setSaving(true);
    try {
      const normalized = await api.put<SettingsPayload>("/settings", settings);
      setSettings(normalized);
      notify("Règles administratives enregistrées.");
    } catch (e: any) {
      notify(e.message, "error");
    }
    setSaving(false);
  };

  const resetRules = async () => {
    try {
      const normalized = await api.post<SettingsPayload>("/settings/reset");
      setSettings(normalized);
      notify("Règles réinitialisées aux valeurs par défaut.");
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const createBackup = async () => {
    try {
      const result = await api.post<{ created: string }>("/backup/create");
      notify(`Point de sauvegarde créé : ${result.created}`);
      load();
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const restore = async (name: string) => {
    if (!window.confirm(`Restaurer la sauvegarde « ${name} » ? Les données actuelles seront remplacées.`))
      return;
    try {
      await api.post(`/backup/restore/${name}`);
      notify("Sauvegarde restaurée.");
    } catch (e: any) {
      notify(e.message, "error");
    }
  };

  const importJson = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    fetch("/api/backup/import.json", { method: "POST", body: form })
      .then(async (res) => {
        if (!res.ok) {
          const body = await res.json();
          throw new Error(typeof body.detail === "string" ? body.detail : "Importation impossible");
        }
        notify("Données importées avec succès.");
      })
      .catch((e) => notify(e.message, "error"));
    event.target.value = "";
  };

  return (
    <div className="max-w-[1000px] mx-auto">
      <PageHeader
        title="Paramètres et règles administratives"
        subtitle="Conditions d'avancement, simulation, sauvegardes et exportations"
        actions={
          <button className="btn-primary" onClick={save} disabled={saving}>
            <Save className="w-3.5 h-3.5" /> Enregistrer
          </button>
        }
      />

      <div className="card p-5 mb-4">
        <div className="card-title mb-4">Conditions d'avancement</div>
        <div className="grid grid-cols-3 gap-4 mb-4">
          <Field label="Ancienneté de service minimale (ans)">
            <input type="number" className="input w-full" min="0" step="0.5"
              value={settings.rules.min_service_years}
              onChange={(e) => updateRule(["rules", "min_service_years"], Number(e.target.value))} />
          </Field>
          <Field label="Évaluation minimale (sur 20)">
            <input type="number" className="input w-full" min="0" max="20" step="0.5"
              value={settings.rules.min_evaluation}
              onChange={(e) => updateRule(["rules", "min_evaluation"], Number(e.target.value))} />
          </Field>
          <Field label="Formation obligatoire">
            <label className="flex items-center gap-2 py-2 text-[12.5px] cursor-pointer">
              <input type="checkbox" checked={settings.rules.require_training}
                onChange={(e) => updateRule(["rules", "require_training"], e.target.checked)} />
              Exiger une formation validée
            </label>
          </Field>
        </div>

        <div className="card-title mb-2">Ancienneté minimale dans le grade (années)</div>
        <div className="grid grid-cols-4 gap-2 mb-4">
          {ranks.map((rank) => (
            <div key={rank.code} className="flex items-center gap-2">
              <span className="text-[11px] text-slate-500 w-32 truncate"
                title={rank.labels["Terre"]}>{rank.labels["Terre"]}</span>
              <input type="number" className="input !py-1 w-16" min="0" step="0.5"
                value={settings.rules.min_grade_seniority[rank.code] ?? 2}
                onChange={(e) => updateRule(
                  ["rules", "min_grade_seniority", rank.code], Number(e.target.value))} />
            </div>
          ))}
        </div>

        <div className="card-title mb-2">Quotas annuels de promotion par catégorie</div>
        <div className="grid grid-cols-5 gap-3">
          {Object.entries(CATEGORY_LABELS).map(([code, label]) => (
            <Field key={code} label={label}>
              <input type="number" className="input w-full" min="0"
                value={settings.rules.quotas_per_year[code] ?? 0}
                onChange={(e) => updateRule(
                  ["rules", "quotas_per_year", code], Number(e.target.value))} />
            </Field>
          ))}
        </div>
      </div>

      <div className="card p-5 mb-4">
        <div className="card-title mb-4">Simulation temporelle</div>
        <div className="grid grid-cols-3 gap-4">
          <Field label="Âge de départ en retraite">
            <input type="number" className="input w-full" min="50" max="80"
              value={settings.simulation.retirement_age}
              onChange={(e) => updateRule(["simulation", "retirement_age"], Number(e.target.value))} />
          </Field>
          <Field label="Nouvelles recrues par mois">
            <input type="number" className="input w-full" min="0" max="100"
              value={settings.simulation.monthly_recruits}
              onChange={(e) => updateRule(["simulation", "monthly_recruits"], Number(e.target.value))} />
          </Field>
          <Field label="Avancement automatique">
            <label className="flex items-start gap-2 py-2 text-[12.5px] cursor-pointer">
              <input type="checkbox" checked={!!settings.simulation.auto_promotion}
                onChange={(e) => updateRule(["simulation", "auto_promotion"], e.target.checked)} />
              <span>
                Activer
                <span className="block text-[10.5px] text-amber-600">
                  Les promotions deviennent automatiques — désactivé par défaut.
                </span>
              </span>
            </label>
          </Field>
        </div>
      </div>

      <div className="card p-5 mb-4">
        <div className="card-title mb-4">Exportation et importation</div>
        <div className="flex flex-wrap gap-2">
          <button className="btn-secondary" onClick={() => downloadFile("/backup/personnel.csv", "personnel.csv")}>
            <Download className="w-3.5 h-3.5" /> Exporter le personnel (CSV)
          </button>
          <button className="btn-secondary" onClick={() => downloadFile("/backup/all.json", "export-complet.json")}>
            <Download className="w-3.5 h-3.5" /> Exporter la base (JSON)
          </button>
          <label className="btn-secondary cursor-pointer">
            <Upload className="w-3.5 h-3.5" /> Importer un export JSON
            <input type="file" accept=".json" className="hidden" onChange={importJson} />
          </label>
        </div>
      </div>

      <div className="card p-5">
        <div className="card-title mb-4">Points de sauvegarde</div>
        <button className="btn-khaki mb-3" onClick={createBackup}>
          <Database className="w-3.5 h-3.5" /> Créer un point de sauvegarde
        </button>
        <div className="space-y-1.5">
          {backups.map((name) => (
            <div key={name} className="flex items-center justify-between bg-slate-50 rounded px-3 py-2">
              <span className="text-[12px] text-slate-600 font-mono">{name}</span>
              <button className="btn-secondary !py-1 !px-2 text-[11px]"
                onClick={() => restore(name)}>
                <RotateCcw className="w-3 h-3" /> Restaurer
              </button>
            </div>
          ))}
          {backups.length === 0 && (
            <div className="text-[11.5px] text-slate-400">
              Aucun point de sauvegarde. La base est néanmoins sauvegardée automatiquement
              à chaque opération (SQLite).
            </div>
          )}
        </div>
        <div className="flex items-start gap-2 mt-4 text-[11px] text-slate-400">
          <ShieldAlert className="w-3.5 h-3.5 shrink-0 mt-0.5" />
          La restauration remplace l'intégralité des données actuelles par le contenu du
          point de sauvegarde choisi.
        </div>
      </div>
    </div>
  );
};

export default Parametres;
