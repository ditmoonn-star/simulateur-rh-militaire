import React from "react";
import { Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { SimulationProvider } from "./context/SimulationContext";
import { ToastProvider } from "./context/ToastContext";
import Dashboard from "./pages/Dashboard";
import Personnel from "./pages/Personnel";
import PersonnelDetail from "./pages/PersonnelDetail";
import Organigramme from "./pages/Organigramme";
import Promotions from "./pages/Promotions";
import Mutations from "./pages/Mutations";
import Nominations from "./pages/Nominations";
import Recrutement from "./pages/Recrutement";
import Journal from "./pages/Journal";
import Parametres from "./pages/Parametres";

const App: React.FC = () => (
  <ToastProvider>
    <SimulationProvider>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="personnel" element={<Personnel />} />
          <Route path="personnel/:id" element={<PersonnelDetail />} />
          <Route path="organigramme" element={<Organigramme />} />
          <Route path="promotions" element={<Promotions />} />
          <Route path="mutations" element={<Mutations />} />
          <Route path="nominations" element={<Nominations />} />
          <Route path="recrutement" element={<Recrutement />} />
          <Route path="journal" element={<Journal />} />
          <Route path="parametres" element={<Parametres />} />
        </Route>
      </Routes>
    </SimulationProvider>
  </ToastProvider>
);

export default App;
