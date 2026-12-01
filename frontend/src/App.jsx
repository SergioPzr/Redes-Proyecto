import { useCallback, useEffect, useState } from "react";
import AgentDrawer from "./components/AgentDrawer.jsx";
import HistorialTab from "./components/HistorialTab.jsx";
import ManualesTab from "./components/ManualesTab.jsx";
import Navbar from "./components/Navbar.jsx";
import ResumenTab from "./components/ResumenTab.jsx";
import ServiciosTab from "./components/ServiciosTab.jsx";

export default function App() {
  const [activeTab, setActiveTab] = useState("resumen");
  const [isDrawerOpen, setIsDrawerOpen] = useState(true);
  const [resetSignal, setResetSignal] = useState(0);
  const [pendingPrompt, setPendingPrompt] = useState(null);

  const [mantenimientos, setMantenimientos] = useState([]);
  const [loadingMantenimientos, setLoadingMantenimientos] = useState(true);
  const [activePlateFilter, setActivePlateFilter] = useState("");
  const [combustible, setCombustible] = useState({
    ciudad: "Lima Metropolitana",
    moneda: "S/",
    unidad: "galón",
    items: [],
  });

  const fetchMantenimientos = useCallback(async (placa = "") => {
    setLoadingMantenimientos(true);
    try {
      const qs = placa ? `?placa=${encodeURIComponent(placa)}` : "";
      const res = await fetch(`/api/mantenimientos${qs}`);
      if (res.ok) {
        const data = await res.json();
        setMantenimientos(data.items || []);
      }
    } catch {
      // Mantiene estado actual ante fallo temporal
    } finally {
      setLoadingMantenimientos(false);
    }
  }, []);

  const fetchCombustible = useCallback(async () => {
    try {
      const res = await fetch("/api/combustible");
      if (res.ok) {
        const data = await res.json();
        setCombustible(data);
      }
    } catch {
      // Mantiene estado por defecto
    }
  }, []);

  useEffect(() => {
    fetchMantenimientos();
    fetchCombustible();
  }, [fetchMantenimientos, fetchCombustible]);

  const handleSearchPlate = (placa) => {
    setActivePlateFilter(placa);
    fetchMantenimientos(placa);
  };

  const handleClearPlateFilter = () => {
    setActivePlateFilter("");
    fetchMantenimientos("");
  };

  const handleNewQuery = () => {
    setActiveTab("resumen");
    setActivePlateFilter("");
    fetchMantenimientos("");
    setResetSignal((n) => n + 1);
    setIsDrawerOpen(true);
  };

  const handleScheduleService = (promptText) => {
    setPendingPrompt({ text: promptText, autoSend: false });
    setIsDrawerOpen(true);
  };

  const handleAskManualQuestion = (questionText) => {
    setPendingPrompt({ text: questionText, autoSend: true });
    setIsDrawerOpen(true);
  };

  const handleAgentReply = useCallback(() => {
    fetchMantenimientos(activePlateFilter);
  }, [activePlateFilter, fetchMantenimientos]);

  return (
    <div className="min-h-screen flex flex-col bg-[#FAFAF9] text-stone-900">
      <Navbar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        onToggleDrawer={() => setIsDrawerOpen((prev) => !prev)}
        onNewQuery={handleNewQuery}
      />

      <main className="flex-1 overflow-y-auto">
        <div className="max-w-[1100px] mx-auto w-full px-4 sm:px-6 py-8">
          {activeTab === "resumen" && (
            <ResumenTab
              mantenimientos={mantenimientos}
              combustible={combustible}
              loadingMantenimientos={loadingMantenimientos}
              activePlateFilter={activePlateFilter}
              onSearchPlate={handleSearchPlate}
              onClearPlateFilter={handleClearPlateFilter}
            />
          )}

          {activeTab === "servicios" && (
            <ServiciosTab onScheduleService={handleScheduleService} />
          )}

          {activeTab === "historial" && (
            <HistorialTab
              mantenimientos={mantenimientos}
              loadingMantenimientos={loadingMantenimientos}
              activePlateFilter={activePlateFilter}
              onSearchPlate={handleSearchPlate}
              onClearPlateFilter={handleClearPlateFilter}
              onCitaCreated={(updatedItems) => {
                setActivePlateFilter("");
                if (updatedItems) {
                  setMantenimientos(updatedItems);
                } else {
                  fetchMantenimientos("");
                }
              }}
            />
          )}

          {activeTab === "manuales" && (
            <ManualesTab onAskManualQuestion={handleAskManualQuestion} />
          )}
        </div>
      </main>

      <AgentDrawer
        isOpen={isDrawerOpen}
        onToggle={() => setIsDrawerOpen((prev) => !prev)}
        onResetSignal={resetSignal}
        pendingPrompt={pendingPrompt}
        onConsumePendingPrompt={() => setPendingPrompt(null)}
        onAgentReply={handleAgentReply}
      />
    </div>
  );
}
