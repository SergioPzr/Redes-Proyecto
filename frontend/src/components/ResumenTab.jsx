import { useState } from "react";
import StatusBadge from "./StatusBadge.jsx";

export default function ResumenTab({
  mantenimientos,
  combustible,
  loadingMantenimientos,
  activePlateFilter,
  onSearchPlate,
  onClearPlateFilter,
}) {
  const [plateInput, setPlateInput] = useState(activePlateFilter || "");

  const handleSubmit = (e) => {
    e.preventDefault();
    onSearchPlate(plateInput.trim());
  };

  const handleClear = () => {
    setPlateInput("");
    onClearPlateFilter();
  };

  const fuelItems = combustible?.items || [];

  return (
    <div className="space-y-6">
      {/* Buscador rápido de placa */}
      <section aria-label="Buscador rápido de placa">
        <form
          onSubmit={handleSubmit}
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
            placeholder="Consulta el historial de tu vehículo por placa, ej. ABC-123"
            className="flex-1 border-0 bg-transparent text-sm text-stone-900 placeholder-stone-400 focus:outline-none focus:ring-0 py-2 uppercase"
          />
          {activePlateFilter && (
            <button
              type="button"
              onClick={handleClear}
              className="px-3 py-2 rounded-lg text-xs font-medium text-stone-500 hover:text-stone-900 hover:bg-stone-100 transition-colors cursor-pointer"
            >
              Limpiar
            </button>
          )}
          <button
            type="submit"
            className="px-5 py-2.5 rounded-lg bg-[#EA580C] hover:bg-[#C2410C] text-white font-display font-semibold text-sm transition-colors flex items-center gap-1.5 flex-shrink-0 cursor-pointer"
          >
            <span className="material-symbols-outlined text-[18px]">search</span>
            <span>Buscar</span>
          </button>
        </form>
      </section>

      {/* Precios de Combustible Hoy */}
      <section aria-label="Precios de Combustible Hoy" className="space-y-2.5">
        <div className="flex items-center justify-between">
          <h2 className="font-display font-semibold text-sm text-stone-800 flex items-center gap-2">
            <span className="material-symbols-outlined text-[18px] text-[#EA580C]">
              local_gas_station
            </span>
            <span>Precios de Combustible Hoy</span>
          </h2>
          <span className="text-xs text-stone-500">
            {combustible?.ciudad || "Lima Metropolitana"} • {combustible?.moneda || "S/"} por{" "}
            {combustible?.unidad || "galón"}
          </span>
        </div>

        <div className="bg-white rounded-xl border border-[#E7E5E4] grid grid-cols-1 sm:grid-cols-3 divide-y sm:divide-y-0 sm:divide-x divide-[#E7E5E4]">
          {fuelItems.map((item) => (
            <div
              key={item.tipo}
              className="p-4 flex items-center justify-between sm:flex-col sm:items-start sm:gap-1"
            >
              <div>
                <span className="text-xs font-medium text-stone-500">
                  {item.tipo}
                </span>
                <span className="block text-[11px] text-stone-400">
                  {item.detalle}
                </span>
              </div>
              <div className="font-display font-bold text-xl text-stone-900">
                {item.moneda} {Number(item.precio).toFixed(2)}{" "}
                <span className="text-xs font-normal text-stone-400">
                  / {item.unidad}
                </span>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Últimos mantenimientos registrados */}
      <section
        aria-label="Últimos mantenimientos registrados"
        className="bg-white rounded-xl border border-[#E7E5E4] overflow-hidden"
      >
        <div className="px-5 py-4 border-b border-[#E7E5E4] flex items-center justify-between">
          <div>
            <h2 className="font-display font-semibold text-sm text-stone-900">
              {activePlateFilter
                ? `Resultados para placa "${activePlateFilter.toUpperCase()}"`
                : "Últimos Mantenimientos Registrados"}
            </h2>
            <p className="text-xs text-stone-500 mt-0.5">
              Registros recientes sincronizados con SQLite
            </p>
          </div>
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-stone-100 text-stone-600 text-xs font-medium">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
            {mantenimientos.length} registros
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-stone-50/70 border-b border-[#E7E5E4] text-[11px] font-display font-semibold uppercase tracking-wider text-stone-500">
                <th className="py-3 px-5">Placa</th>
                <th className="py-3 px-5">Servicio</th>
                <th className="py-3 px-5">Kilometraje</th>
                <th className="py-3 px-5">Fecha Cita</th>
                <th className="py-3 px-5 text-right">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E7E5E4] text-sm">
              {loadingMantenimientos ? (
                <tr>
                  <td colSpan={5} className="py-8 px-5 text-center text-stone-400">
                    Cargando registros desde SQLite...
                  </td>
                </tr>
              ) : mantenimientos.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-8 px-5 text-center text-stone-500">
                    No se encontraron mantenimientos para esta búsqueda.
                  </td>
                </tr>
              ) : (
                mantenimientos.map((row) => (
                  <tr
                    key={row.id}
                    className="hover:bg-stone-50/60 transition-colors"
                  >
                    <td className="py-3.5 px-5 font-display font-semibold text-stone-900 font-mono">
                      {row.placa}
                    </td>
                    <td className="py-3.5 px-5 text-stone-700">
                      <div className="font-medium text-stone-800">{row.servicio}</div>
                      <div className="text-xs text-stone-400">{row.vehiculo}</div>
                    </td>
                    <td className="py-3.5 px-5 text-stone-500">
                      {Number(row.kilometraje || 0).toLocaleString("es-PE")} km
                    </td>
                    <td className="py-3.5 px-5 text-stone-500 text-xs">
                      {row.fecha_cita}
                    </td>
                    <td className="py-3.5 px-5 text-right">
                      <StatusBadge estado={row.estado} />
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
