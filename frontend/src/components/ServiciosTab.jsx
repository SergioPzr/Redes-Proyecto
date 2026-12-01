import { SERVICIOS_CATALOGO } from "../data/catalog.js";

export default function ServiciosTab({ onScheduleService }) {
  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <div>
          <h1 className="font-display font-bold text-lg text-stone-900">
            Servicios y Tarifario Referencial (Lima 2026)
          </h1>
          <p className="text-sm text-stone-500">
            Tarifas transparentes basadas en nuestras guías técnicas (AM-ATC-001, AM-MNT-001, AM-SIS-001 y AM-DGN-001).
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-orange-50 text-[#EA580C] border border-orange-200/70 text-xs font-medium self-start">
          <span className="material-symbols-outlined text-[15px]">verified</span>
          Garantía 30 días o 1,000 km
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {SERVICIOS_CATALOGO.map((srv) => (
          <article
            key={srv.id}
            className="bg-white rounded-xl border border-[#E7E5E4] p-5 flex flex-col justify-between gap-4 hover:border-stone-300 transition-colors"
          >
            <div className="space-y-2.5">
              <div className="flex items-start justify-between gap-3">
                <h2 className="font-display font-semibold text-sm text-stone-900 leading-snug">
                  {srv.nombre}
                </h2>
                <span className="px-2.5 py-0.5 rounded-full bg-stone-100 text-stone-600 text-[11px] font-mono font-medium flex-shrink-0">
                  {srv.guia}
                </span>
              </div>

              <div className="flex items-baseline gap-3">
                <span className="font-display font-bold text-lg text-[#EA580C]">
                  {srv.precio}
                </span>
                <span className="text-xs text-stone-400">
                  • Duración aprox. {srv.duracion}
                </span>
              </div>

              <p className="text-xs text-stone-600 leading-relaxed">
                {srv.detalle}
              </p>
            </div>

            <div className="pt-2 border-t border-[#E7E5E4]/80 flex justify-end">
              <button
                type="button"
                onClick={() =>
                  onScheduleService(
                    `Quiero agendar este servicio: ${srv.nombre}. ¿Qué datos necesitas?`
                  )
                }
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-[#EA580C] hover:bg-[#C2410C] text-white font-display font-medium text-xs transition-colors cursor-pointer"
              >
                <span className="material-symbols-outlined text-[16px]">
                  calendar_add_on
                </span>
                <span>Agendar este servicio</span>
              </button>
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
