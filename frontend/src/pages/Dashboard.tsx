import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  BarChart, Bar, PieChart, Pie, Cell, ResponsiveContainer, Tooltip,
  XAxis, YAxis, CartesianGrid, LineChart, Line, Legend,
} from "recharts";
import { api } from "../api/client";
import type { DashboardStats } from "../types";
import { PageHeader, StatCard, Badge } from "../components/ui";
import { STATUS_LABELS } from "../types";

const COLORS = ["#1f4565", "#2f5a80", "#52779c", "#839fbd", "#666d43", "#9ba36f", "#b7bd94"];

const Dashboard: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);

  useEffect(() => {
    api.get<DashboardStats>("/dashboard/stats").then(setStats).catch(() => {});
  }, []);

  if (!stats) return <div className="text-slate-400 text-center py-20">Chargement des statistiques…</div>;

  return (
    <div className="max-w-[1400px] mx-auto">
      <PageHeader
        title="Tableau de bord des effectifs"
        subtitle={`Situation au ${new Date(stats.game_date + "T00:00:00").toLocaleDateString("fr-FR")}`}
      />

      <div className="grid grid-cols-4 gap-3 mb-5">
        <StatCard label="Effectif total" value={stats.total} hint="Hors retraités et recrues en attente" />
        <StatCard label="Officiers" value={stats.officiers} tone="navy"
          hint={`${((stats.officiers / Math.max(1, stats.total)) * 100).toFixed(1)} % de l'effectif`} />
        <StatCard label="Sous-officiers" value={stats.sous_officiers} tone="khaki"
          hint={`${((stats.sous_officiers / Math.max(1, stats.total)) * 100).toFixed(1)} % de l'effectif`} />
        <StatCard label="Militaires du rang" value={stats.militaires_rang} tone="slate"
          hint={`${((stats.militaires_rang / Math.max(1, stats.total)) * 100).toFixed(1)} % de l'effectif`} />
      </div>

      <div className="grid grid-cols-4 gap-3 mb-5">
        <StatCard label="Postes vacants" value={`${stats.vacant_positions} / ${stats.total_positions}`} tone="red" />
        <StatCard label="Promotions en attente" value={stats.pending_promotions} tone="navy" />
        <StatCard label="Mutations en attente" value={stats.pending_mutations} tone="navy" />
        <StatCard label="Recrues disponibles" value={stats.candidates} tone="khaki" />
      </div>

      <div className="grid grid-cols-2 gap-4 mb-4">
        <div className="card p-4">
          <div className="card-title mb-3">Répartition par catégorie</div>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={stats.by_category} dataKey="count" nameKey="category"
                cx="50%" cy="50%" innerRadius={50} outerRadius={80} paddingAngle={2}>
                {stats.by_category.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip formatter={(v: number) => `${v} militaires`} />
              <Legend wrapperStyle={{ fontSize: 11 }} />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="card p-4">
          <div className="card-title mb-3">Évolution des effectifs</div>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={stats.snapshots}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="date" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 10 }} />
              <Tooltip />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <Line type="monotone" dataKey="total" name="Total" stroke="#1f4565" strokeWidth={2} />
              <Line type="monotone" dataKey="officiers" name="Officiers" stroke="#666d43" strokeWidth={2} />
              <Line type="monotone" dataKey="sous_officiers" name="Sous-officiers" stroke="#52779c" strokeWidth={2} />
              <Line type="monotone" dataKey="militaires_rang" name="Militaires du rang" stroke="#839fbd" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div className="card p-4">
          <div className="card-title mb-3">Effectif par grade</div>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={stats.by_rank.slice(0, 12)} layout="vertical" margin={{ left: 30 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis type="number" tick={{ fontSize: 10 }} />
              <YAxis type="category" dataKey="rank" tick={{ fontSize: 9.5 }} width={150} />
              <Tooltip />
              <Bar dataKey="count" name="Militaires" fill="#1f4565" radius={[0, 3, 3, 0]} barSize={12} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card p-4">
          <div className="card-title mb-3">Répartition par armée</div>
          <ResponsiveContainer width="100%" height={200}>
            <BarChart data={stats.by_branch}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="branch" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 10 }} />
              <Tooltip />
              <Bar dataKey="count" name="Militaires" fill="#666d43" radius={[3, 3, 0, 0]} barSize={28} />
            </BarChart>
          </ResponsiveContainer>
          <div className="flex flex-wrap gap-1.5 mt-3">
            {Object.entries(stats.by_status).map(([status, count]) => (
              <Badge key={status} tone="bg-slate-100 text-slate-600">
                {STATUS_LABELS[status] ?? status} : {count}
              </Badge>
            ))}
          </div>
          <Link to="/personnel" className="btn-secondary mt-4">Consulter les effectifs</Link>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
