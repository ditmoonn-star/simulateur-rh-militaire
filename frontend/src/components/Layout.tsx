import React from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  LayoutDashboard, Users, Network, TrendingUp, Repeat, Award,
  UserPlus, ScrollText, Settings, Pause, Play, ChevronRight,
  ChevronsRight, FastForward, Shield,
} from "lucide-react";
import { useSimulation } from "../context/SimulationContext";

const NAV = [
  { to: "/", label: "Tableau de bord", icon: LayoutDashboard },
  { to: "/personnel", label: "Effectifs", icon: Users },
  { to: "/organigramme", label: "Organigramme", icon: Network },
  { to: "/promotions", label: "Promotions", icon: TrendingUp },
  { to: "/mutations", label: "Mutations", icon: Repeat },
  { to: "/nominations", label: "Nominations", icon: Award },
  { to: "/recrutement", label: "Recrutement & Formation", icon: UserPlus },
  { to: "/journal", label: "Journal administratif", icon: ScrollText },
  { to: "/parametres", label: "Paramètres", icon: Settings },
];

function formatDate(iso: string | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso + "T00:00:00");
  return d.toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
}

const TopBar: React.FC = () => {
  const { state, advance, togglePause, setSpeed } = useSimulation();
  return (
    <header className="h-14 bg-navy-800 text-white flex items-center px-5 gap-6 shadow z-10">
      <div className="flex items-center gap-2.5">
        <Shield className="w-5 h-5 text-khaki-300" />
        <div>
          <div className="font-semibold text-[13.5px] leading-tight tracking-wide">
            SIMULATEUR RH — ARMÉE FRANÇAISE
          </div>
          <div className="text-[10px] text-navy-200 leading-tight">
            Gestion administrative du personnel
          </div>
        </div>
      </div>
      <div className="flex-1" />
      <div className="flex items-center gap-3">
        <div className="text-right">
          <div className="text-[10px] uppercase tracking-wider text-navy-300">Date du jeu</div>
          <div className="text-[13px] font-medium capitalize">{formatDate(state?.current_date)}</div>
        </div>
        <div className="flex items-center gap-1 bg-navy-900 rounded px-1.5 py-1">
          <button
            onClick={() => togglePause()}
            className="p-1.5 rounded hover:bg-navy-700"
            title={state?.paused ? "Reprendre la simulation" : "Mettre en pause"}
          >
            {state?.paused ? <Play className="w-4 h-4 text-khaki-300" /> : <Pause className="w-4 h-4" />}
          </button>
          <button onClick={() => advance(1)} className="p-1.5 rounded hover:bg-navy-700" title="Avancer d'un jour">
            <ChevronRight className="w-4 h-4" />
          </button>
          <button onClick={() => advance(7)} className="p-1.5 rounded hover:bg-navy-700" title="Avancer d'une semaine">
            <ChevronsRight className="w-4 h-4" />
          </button>
          <button onClick={() => advance(30)} className="p-1.5 rounded hover:bg-navy-700" title="Avancer d'un mois">
            <FastForward className="w-4 h-4" />
          </button>
        </div>
        <select
          value={state?.speed ?? 1}
          onChange={(e) => setSpeed(Number(e.target.value))}
          className="bg-navy-900 text-white text-[12px] rounded px-2 py-1.5 border border-navy-600 focus:outline-none"
          title="Vitesse de simulation (jours par tick)"
        >
          <option value={1}>1 j / tick</option>
          <option value={7}>7 j / tick</option>
          <option value={15}>15 j / tick</option>
          <option value={30}>30 j / tick</option>
        </select>
        <span
          className={`badge ${
            state?.paused ? "bg-slate-600 text-slate-100" : "bg-khaki-600 text-white"
          }`}
        >
          {state?.paused ? "PAUSE" : "SIMULATION ACTIVE"}
        </span>
      </div>
    </header>
  );
};

const Sidebar: React.FC = () => (
  <aside className="w-60 bg-navy-900 text-navy-100 flex flex-col shrink-0">
    <nav className="flex-1 py-4">
      {NAV.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          end={to === "/"}
          className={({ isActive }) =>
            `flex items-center gap-2.5 px-5 py-2.5 text-[12.5px] border-l-2 transition-colors ${
              isActive
                ? "bg-navy-800 border-khaki-400 text-white font-medium"
                : "border-transparent hover:bg-navy-800/60 text-navy-200"
            }`
          }
        >
          <Icon className="w-4 h-4" />
          {label}
        </NavLink>
      ))}
    </nav>
    <div className="px-5 py-4 text-[10.5px] text-navy-400 border-t border-navy-800">
      Données fictives — usage de simulation
    </div>
  </aside>
);

export const Layout: React.FC = () => (
  <div className="h-full flex flex-col">
    <TopBar />
    <div className="flex-1 flex min-h-0">
      <Sidebar />
      <main className="flex-1 overflow-y-auto p-6">
        <Outlet />
      </main>
    </div>
  </div>
);
