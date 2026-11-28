import React from "react";
import { STATUS_LABELS, PROMO_STATUS_LABELS, MUT_STATUS_LABELS } from "../types";

export const StatCard: React.FC<{
  label: string;
  value: React.ReactNode;
  hint?: string;
  tone?: "navy" | "khaki" | "slate" | "red";
}> = ({ label, value, hint, tone = "navy" }) => {
  const tones: Record<string, string> = {
    navy: "border-l-navy-600",
    khaki: "border-l-khaki-600",
    slate: "border-l-slate-400",
    red: "border-l-red-500",
  };
  return (
    <div className={`card border-l-4 ${tones[tone]} px-4 py-3`}>
      <div className="card-title">{label}</div>
      <div className="text-[22px] font-semibold text-navy-800 mt-0.5 leading-none">{value}</div>
      {hint && <div className="text-[11px] text-slate-400 mt-1">{hint}</div>}
    </div>
  );
};

export const Badge: React.FC<{ children: React.ReactNode; tone?: string }> = ({
  children,
  tone = "bg-slate-100 text-slate-600",
}) => <span className={`badge ${tone}`}>{children}</span>;

const statusTones: Record<string, string> = {
  en_activite: "bg-khaki-100 text-khaki-800",
  en_formation: "bg-sky-100 text-sky-700",
  en_mutation: "bg-amber-100 text-amber-700",
  en_disponibilite: "bg-purple-100 text-purple-700",
  en_attente: "bg-slate-200 text-slate-600",
  en_retraite: "bg-slate-100 text-slate-400",
};

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => (
  <Badge tone={statusTones[status] ?? "bg-slate-100 text-slate-600"}>
    {STATUS_LABELS[status] ?? status}
  </Badge>
);

export const PromoBadge: React.FC<{ status: string }> = ({ status }) => {
  const tones: Record<string, string> = {
    proposee: "bg-sky-100 text-sky-700",
    programmee: "bg-amber-100 text-amber-700",
    validee: "bg-khaki-100 text-khaki-800",
    refusee: "bg-red-100 text-red-600",
  };
  return <Badge tone={tones[status] ?? ""}>{PROMO_STATUS_LABELS[status] ?? status}</Badge>;
};

export const MutBadge: React.FC<{ status: string }> = ({ status }) => {
  const tones: Record<string, string> = {
    en_attente: "bg-sky-100 text-sky-700",
    programmee: "bg-amber-100 text-amber-700",
    executee: "bg-khaki-100 text-khaki-800",
    refusee: "bg-red-100 text-red-600",
  };
  return <Badge tone={tones[status] ?? ""}>{MUT_STATUS_LABELS[status] ?? status}</Badge>;
};

export const Modal: React.FC<{
  open: boolean;
  title: string;
  onClose: () => void;
  children: React.ReactNode;
  width?: string;
}> = ({ open, title, onClose, children, width = "max-w-lg" }) => {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-40 flex items-center justify-center bg-slate-900/40 p-6">
      <div className={`bg-white rounded-lg shadow-xl w-full ${width} max-h-[90vh] flex flex-col`}>
        <div className="flex items-center justify-between px-5 py-3 border-b border-slate-200">
          <h2 className="font-semibold text-navy-800 text-[14px]">{title}</h2>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600 text-lg leading-none">
            ×
          </button>
        </div>
        <div className="p-5 overflow-y-auto">{children}</div>
      </div>
    </div>
  );
};

export const PageHeader: React.FC<{ title: string; subtitle?: string; actions?: React.ReactNode }> = ({
  title,
  subtitle,
  actions,
}) => (
  <div className="flex items-end justify-between mb-5">
    <div>
      <h1 className="text-[18px] font-semibold text-navy-800">{title}</h1>
      {subtitle && <p className="text-[12.5px] text-slate-500 mt-0.5">{subtitle}</p>}
    </div>
    {actions && <div className="flex items-center gap-2">{actions}</div>}
  </div>
);

export const Field: React.FC<{ label: string; children: React.ReactNode }> = ({ label, children }) => (
  <div>
    <label className="label">{label}</label>
    {children}
  </div>
);

export const EmptyState: React.FC<{ message: string }> = ({ message }) => (
  <div className="text-center text-slate-400 py-10 text-[12.5px]">{message}</div>
);

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  return new Date(iso + (iso.length === 10 ? "T00:00:00" : "")).toLocaleDateString("fr-FR");
}
