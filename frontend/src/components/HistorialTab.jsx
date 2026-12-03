import { useState } from "react";
import { SERVICIOS_CATALOGO } from "../data/catalog.js";
import StatusBadge from "./StatusBadge.jsx";

const EMPTY_FORM = {
  placa: "",
  vehiculo: "",
  cliente: "",
  email: "",
  servicio: SERVICIOS_CATALOGO[0].nombre,
  kilometraje: "",
  fecha_cita: "",
};

export default function HistorialTab({
  mantenimientos,
  loadingMantenimientos,
  activePlateFilter,
  onSearchPlate,
  onClearPlateFilter,
  onCitaCreated,
}) {
  const [plateInput, setPlateInput] = useState(activePlateFilter || "");
  const [form, setForm] = useState(EMPTY_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState(null);

  const [actionBusyId, setActionBusyId] = useState(null);
  const [confirmCancelId, setConfirmCancelId] = useState(null);
  const [rescheduleId, setRescheduleId] = useState(null);
  const [newFechaInput, setNewFechaInput] = useState("");
  const [tableFeedback, setTableFeedback] = useState(null);

  const handleSearch = (e) => {
    e.preventDefault();
    onSearchPlate(plateInput.trim());
  };

  const handleChange = (field) => (e) => {
    setForm((prev) => ({ ...prev, [field]: e.target.value }));
  };

  const handleSubmitCita = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setFeedback(null);

    try {
      const response = await fetch("/api/citas", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          placa: form.placa.trim().toUpperCase(),
          vehiculo: form.vehiculo.trim(),
          cliente: form.cliente.trim(),
          email: form.email.trim(),
          servicio: form.servicio.trim(),
          kilometraje: Number(form.kilometraje || 0),
          fecha_cita: form.fecha_cita.trim(),
        }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "No se pudo registrar la cita.");
      }

      setFeedback({ type: "success", text: data.message });
      setForm(EMPTY_FORM);
      onCitaCreated(data.items);
    } catch (err) {
      setFeedback({
        type: "error",
        text: err.message || "Error al conectar con el servidor.",
      });
    } finally {
      setSubmitting(false);
    }
  };

  const handleCancelCita = async (row) => {
    setActionBusyId(row.id);
    setTableFeedback(null);
    try {
      const response = await fetch(`/api/mantenimientos/${row.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          nuevo_estado: "Cancelado",
          observaciones: "Cita cancelada por el cliente.",
        }),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "No se pudo cancelar la cita.");
      }
      setConfirmCancelId(null);
      setTableFeedback({ type: "success", text: data.message });
      onCitaCreated(data.items);
    } catch (err) {
      setTableFeedback({
        type: "error",
        text: err.message || "Error al cancelar la cita.",
      });
    } finally {
      setActionBusyId(null);
    }
  };

  const handleStartReschedule = (row) => {
    setConfirmCancelId(null);
    setRescheduleId(row.id);
    setNewFechaInput(row.fecha_cita || "");
  };

  const handleSaveReschedule = async (row) => {
    const fechaTrim = newFechaInput.trim();
    if (!fechaTrim) return;
    setActionBusyId(row.id);
    setTableFeedback(null);
    try {
      const response = await fetch(`/api/mantenimientos/${row.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          nueva_fecha: fechaTrim,
        }),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "No se pudo reprogramar la cita.");
      }
      setRescheduleId(null);
      setNewFechaInput("");
      setTableFeedback({ type: "success", text: data.message });
      onCitaCreated(data.items);
    } catch (err) {
      setTableFeedback({
        type: "error",
        text: err.message || "Error al reprogramar la cita.",
      });
    } finally {
      setActionBusyId(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* Buscador por placa */}
      <form
        onSubmit={handleSearch}
        className="bg-white rounded-xl border border-[#E7E5E4] p-2 flex items-center gap-2 shadow-sm focus-within:border-[#EA580C] transition-colors"
      >
        <div className="pl-3 flex items-center text-stone-400">
          <span className="material-symbols-outlined text-[22px]">
            directions_car
          </span>
        </div>
        <input
          type="text"
          value={plateInput}
          onChange={(e) => setPlateInput(e.target.value)}
          placeholder="Buscar historial completo por placa (ej. B7X-914)..."
          className="flex-1 border-0 bg-transparent text-sm text-stone-900 placeholder-stone-400 focus:outline-none focus:ring-0 py-2 uppercase"
        />
        {activePlateFilter && (
          <button
            type="button"
            onClick={() => {
              setPlateInput("");
              onClearPlateFilter();
            }}
            className="px-3 py-2 rounded-lg text-xs font-medium text-stone-500 hover:text-stone-900 hover:bg-stone-100 cursor-pointer"
          >
            Ver todos
          </button>
        )}
        <button
          type="submit"
          className="px-5 py-2.5 rounded-lg bg-[#EA580C] hover:bg-[#C2410C] text-white font-display font-semibold text-sm transition-colors flex items-center gap-1.5 cursor-pointer"
        >
          <span className="material-symbols-outlined text-[18px]">search</span>
          <span>Buscar</span>
        </button>
      </form>

      {/* Formulario de registro manual */}
      <section className="bg-white rounded-xl border border-[#E7E5E4] p-5 space-y-4">
        <div>
          <h2 className="font-display font-semibold text-sm text-stone-900">
            Registrar Mantenimiento o Agendar Cita Manual
          </h2>
          <p className="text-xs text-stone-500 mt-0.5">
            Se enviará automáticamente la confirmación a su correo.
          </p>
        </div>

        <form
          onSubmit={handleSubmitCita}
          className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5"
        >
          <div>
            <label className="block text-xs font-medium text-stone-600 mb-1">
              Placa *
            </label>
            <input
              required
              type="text"
              value={form.placa}
              onChange={handleChange("placa")}
              placeholder="ABC-123"
              className="w-full rounded-lg border border-[#E7E5E4] bg-[#FAFAF9] px-3 py-2 text-sm text-stone-900 uppercase focus:border-[#EA580C] focus:bg-white focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-stone-600 mb-1">
              Vehículo (Marca / Modelo) *
            </label>
            <input
              required
              type="text"
              value={form.vehiculo}
              onChange={handleChange("vehiculo")}
              placeholder="Toyota Corolla 1.8"
              className="w-full rounded-lg border border-[#E7E5E4] bg-[#FAFAF9] px-3 py-2 text-sm text-stone-900 focus:border-[#EA580C] focus:bg-white focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-stone-600 mb-1">
              Cliente *
            </label>
            <input
              required
              type="text"
              value={form.cliente}
              onChange={handleChange("cliente")}
              placeholder="Nombre completo"
              className="w-full rounded-lg border border-[#E7E5E4] bg-[#FAFAF9] px-3 py-2 text-sm text-stone-900 focus:border-[#EA580C] focus:bg-white focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-stone-600 mb-1">
              Correo electrónico *
            </label>
            <input
              required
              type="email"
              value={form.email}
              onChange={handleChange("email")}
              placeholder="cliente@correo.com"
              className="w-full rounded-lg border border-[#E7E5E4] bg-[#FAFAF9] px-3 py-2 text-sm text-stone-900 focus:border-[#EA580C] focus:bg-white focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-stone-600 mb-1">
              Servicio *
            </label>
            <input
              required
              type="text"
              value={form.servicio}
              onChange={handleChange("servicio")}
              list="servicios-list"
              className="w-full rounded-lg border border-[#E7E5E4] bg-[#FAFAF9] px-3 py-2 text-sm text-stone-900 focus:border-[#EA580C] focus:bg-white focus:outline-none"
            />
            <datalist id="servicios-list">
              {SERVICIOS_CATALOGO.map((s) => (
                <option key={s.id} value={s.nombre} />
              ))}
            </datalist>
          </div>

          <div className="grid grid-cols-2 gap-2.5">
            <div>
              <label className="block text-xs font-medium text-stone-600 mb-1">
                Kilometraje
              </label>
              <input
                type="number"
                min="0"
                value={form.kilometraje}
                onChange={handleChange("kilometraje")}
                placeholder="45000"
                className="w-full rounded-lg border border-[#E7E5E4] bg-[#FAFAF9] px-3 py-2 text-sm text-stone-900 focus:border-[#EA580C] focus:bg-white focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-stone-600 mb-1">
                Fecha cita *
              </label>
              <input
                required
                type="text"
                value={form.fecha_cita}
                onChange={handleChange("fecha_cita")}
                placeholder="2026-12-05 10:00"
                className="w-full rounded-lg border border-[#E7E5E4] bg-[#FAFAF9] px-3 py-2 text-sm text-stone-900 focus:border-[#EA580C] focus:bg-white focus:outline-none"
              />
            </div>
          </div>

          <div className="sm:col-span-2 lg:col-span-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-1">
            <div className="flex-1">
              {feedback && (
                <div
                  className={`inline-flex items-center gap-2.5 px-3 py-2 rounded-lg border text-xs ${
                    feedback.type === "success"
                      ? "bg-emerald-50 border-emerald-200 text-emerald-800"
                      : "bg-red-50 border-red-200 text-red-700"
                  }`}
                >
                  <span className="font-medium">{feedback.text}</span>
                  <button
                    type="button"
                    onClick={() => setFeedback(null)}
                    title="Limpiar aviso"
                    className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-white/80 hover:bg-white text-stone-600 hover:text-stone-900 border border-current/15 text-[11px] font-medium transition-colors cursor-pointer flex-shrink-0"
                  >
                    <span className="material-symbols-outlined text-[14px]">
                      close
                    </span>
                    <span>Limpiar</span>
                  </button>
                </div>
              )}
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="px-4 py-2 rounded-lg bg-[#EA580C] hover:bg-[#C2410C] disabled:opacity-50 text-white font-display font-semibold text-xs transition-colors cursor-pointer self-end sm:self-center flex-shrink-0"
            >
              {submitting ? "Registrando..." : "Registrar cita"}
            </button>
          </div>
        </form>
      </section>

      {/* Tabla completa */}
      <section className="bg-white rounded-xl border border-[#E7E5E4] overflow-hidden">
        <div className="px-5 py-4 border-b border-[#E7E5E4] flex items-center justify-between gap-3">
          <div>
            <h2 className="font-display font-semibold text-sm text-stone-900">
              Historial Completo de Mantenimientos
            </h2>
          </div>
          <span className="text-xs text-stone-500">
            {mantenimientos.length} registros
          </span>
        </div>

        {tableFeedback && (
          <div className="px-5 py-3 border-b border-[#E7E5E4] bg-[#FAFAF9]">
            <div
              className={`inline-flex items-center gap-2.5 px-3 py-2 rounded-lg border text-xs ${
                tableFeedback.type === "success"
                  ? "bg-emerald-50 border-emerald-200 text-emerald-800"
                  : "bg-red-50 border-red-200 text-red-700"
              }`}
            >
              <span className="font-medium">{tableFeedback.text}</span>
              <button
                type="button"
                onClick={() => setTableFeedback(null)}
                className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-white/80 hover:bg-white text-stone-600 hover:text-stone-900 border border-current/15 text-[11px] font-medium transition-colors cursor-pointer flex-shrink-0"
              >
                <span className="material-symbols-outlined text-[14px]">
                  close
                </span>
                <span>Limpiar</span>
              </button>
            </div>
          </div>
        )}

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-stone-50/70 border-b border-[#E7E5E4] text-[11px] font-display font-semibold uppercase tracking-wider text-stone-500">
                <th className="py-3 px-4">ID</th>
                <th className="py-3 px-4">Placa / Vehículo</th>
                <th className="py-3 px-4">Cliente</th>
                <th className="py-3 px-4">Servicio</th>
                <th className="py-3 px-4">Km</th>
                <th className="py-3 px-4">Fecha Cita</th>
                <th className="py-3 px-4">Estado</th>
                <th className="py-3 px-4 text-right">Acciones</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E7E5E4] text-sm">
              {loadingMantenimientos ? (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-stone-400">
                    Consultando mantenimientos...
                  </td>
                </tr>
              ) : mantenimientos.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-stone-500">
                    Sin registros para mostrar.
                  </td>
                </tr>
              ) : (
                mantenimientos.map((row) => {
                  const estadoLower = (row.estado || "").toLowerCase();
                  const isFinalState =
                    estadoLower.includes("cancel") ||
                    estadoLower.includes("complet");
                  const isBusy = actionBusyId === row.id;

                  return (
                    <tr key={row.id} className="hover:bg-stone-50/60">
                      <td className="py-3 px-4 text-xs text-stone-400 font-mono">
                        #{row.id}
                      </td>
                      <td className="py-3 px-4">
                        <div className="font-display font-semibold text-stone-900 font-mono">
                          {row.placa}
                        </div>
                        <div className="text-xs text-stone-400">
                          {row.vehiculo}
                        </div>
                      </td>
                      <td className="py-3 px-4">
                        <div className="text-stone-800 text-xs font-medium">
                          {row.cliente}
                        </div>
                        <div className="text-[11px] text-stone-400">
                          {row.email}
                        </div>
                      </td>
                      <td className="py-3 px-4 text-stone-700 text-xs">
                        {row.servicio}
                      </td>
                      <td className="py-3 px-4 text-stone-500 text-xs">
                        {Number(row.kilometraje || 0).toLocaleString("es-PE")} km
                      </td>
                      <td className="py-3 px-4 text-stone-500 text-xs">
                        {rescheduleId === row.id ? (
                          <div className="flex items-center gap-1.5">
                            <input
                              type="text"
                              value={newFechaInput}
                              onChange={(e) => setNewFechaInput(e.target.value)}
                              placeholder="2026-12-08 15:00"
                              className="w-32 rounded border border-[#EA580C] bg-white px-2 py-1 text-xs text-stone-900 focus:outline-none"
                            />
                            <button
                              type="button"
                              disabled={isBusy}
                              onClick={() => handleSaveReschedule(row)}
                              className="px-2 py-1 rounded bg-[#EA580C] hover:bg-[#C2410C] text-white text-[11px] font-medium cursor-pointer disabled:opacity-50"
                            >
                              OK
                            </button>
                            <button
                              type="button"
                              onClick={() => setRescheduleId(null)}
                              className="px-1.5 py-1 rounded border border-[#E7E5E4] text-stone-500 hover:text-stone-800 text-[11px] cursor-pointer"
                            >
                              ×
                            </button>
                          </div>
                        ) : (
                          row.fecha_cita
                        )}
                      </td>
                      <td className="py-3 px-4">
                        <StatusBadge estado={row.estado} />
                      </td>
                      <td className="py-3 px-4 text-right">
                        {isFinalState ? (
                          <span className="text-[11px] text-stone-400">—</span>
                        ) : confirmCancelId === row.id ? (
                          <div className="inline-flex items-center gap-1.5">
                            <button
                              type="button"
                              disabled={isBusy}
                              onClick={() => handleCancelCita(row)}
                              className="px-2.5 py-1 rounded bg-red-600 hover:bg-red-700 text-white text-[11px] font-medium cursor-pointer disabled:opacity-50"
                            >
                              {isBusy ? "Cancelando..." : "Confirmar"}
                            </button>
                            <button
                              type="button"
                              disabled={isBusy}
                              onClick={() => setConfirmCancelId(null)}
                              className="px-2 py-1 rounded border border-[#E7E5E4] text-stone-600 hover:bg-stone-100 text-[11px] cursor-pointer"
                            >
                              No
                            </button>
                          </div>
                        ) : (
                          <div className="inline-flex items-center gap-1.5">
                            <button
                              type="button"
                              disabled={isBusy}
                              onClick={() => handleStartReschedule(row)}
                              className="px-2.5 py-1 rounded border border-[#E7E5E4] bg-white hover:bg-stone-50 text-stone-700 text-[11px] font-medium transition-colors cursor-pointer"
                            >
                              Reprogramar
                            </button>
                            <button
                              type="button"
                              disabled={isBusy}
                              onClick={() => {
                                setRescheduleId(null);
                                setConfirmCancelId(row.id);
                              }}
                              className="px-2.5 py-1 rounded border border-red-200 bg-red-50 hover:bg-red-100 text-red-700 text-[11px] font-medium transition-colors cursor-pointer"
                            >
                              Cancelar
                            </button>
                          </div>
                        )}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
