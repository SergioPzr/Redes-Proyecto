import { MANUALES_TECNICOS } from "../data/catalog.js";

export default function ManualesTab({ onAskManualQuestion }) {
  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-display font-bold text-lg text-stone-900">
          Manuales Técnicos
        </h1>
        <p className="text-sm text-stone-500">
          Las 5 guías técnicas oficiales en PDF que respaldan las respuestas del Agente Técnico
        </p>
      </div>

      <div className="space-y-4">
        {MANUALES_TECNICOS.map((manual) => (
          <article
            key={manual.codigo}
            className="bg-white rounded-xl border border-[#E7E5E4] p-5 flex flex-col gap-3.5"
          >
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <div className="w-9 h-9 rounded-lg bg-orange-50 text-[#EA580C] flex items-center justify-center flex-shrink-0">
                  <span className="material-symbols-outlined text-[20px]">
                    menu_book
                  </span>
                </div>
                <div>
                  <h2 className="font-display font-semibold text-sm text-stone-900">
                    {manual.titulo}
                  </h2>
                  <p className="text-xs text-stone-400 font-mono">
                    {manual.archivo}
                  </p>
                </div>
              </div>
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-stone-100 text-stone-600 text-xs font-medium self-start sm:self-center">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                {manual.codigo} • {manual.version}
              </span>
            </div>

            <p className="text-xs text-stone-600 leading-relaxed">
              {manual.resumen}
            </p>

            <div className="flex flex-wrap items-center gap-2 pt-1">
              <span className="text-[11px] font-medium text-stone-400">
                Consultas rápidas:
              </span>
              {manual.preguntasEjemplo.map((pregunta) => (
                <button
                  key={pregunta}
                  type="button"
                  onClick={() => onAskManualQuestion(pregunta)}
                  className="px-3 py-1.5 rounded-full bg-[#FAFAF9] border border-[#E7E5E4] hover:border-[#EA580C] hover:text-[#EA580C] text-xs font-medium text-stone-700 transition-colors cursor-pointer"
                >
                  {pregunta}
                </button>
              ))}
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
