import { HashRouter, Route, Routes } from "react-router-dom";
import { AppDataProvider } from "./api/AppDataContext";
import { Layout } from "./components/Layout";
import { Dashboard } from "./pages/Dashboard";
import { TeamRadar } from "./pages/TeamRadar";
import { DraftLab } from "./pages/DraftLab";
import { Evidence } from "./pages/Evidence";

export default function App() {
  return (
    <AppDataProvider>
      <HashRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<Dashboard />} />
            <Route path="radar" element={<TeamRadar />} />
            <Route path="draft" element={<DraftLab />} />
            <Route path="evidence" element={<Evidence />} />
          </Route>
        </Routes>
      </HashRouter>
    </AppDataProvider>
  );
}
