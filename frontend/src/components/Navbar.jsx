const TABS = [
  { id: "resumen", label: "Resumen" },
  { id: "servicios", label: "Servicios y Tarifario" },
  { id: "historial", label: "Historial por Placa" },
  { id: "manuales", label: "Manuales Técnicos" },
];

export default function Navbar({
  activeTab,
  onSelectTab,
  onToggleDrawer,
  onNewQuery,
}) {
  return (
    <header className="bg-white border-b border-[#E7E5E4] sticky top-0 z-30 flex-shrink-0">
      <div className="h-16 px-4 sm:px-6 flex items-center justify-between">
        {/* Left: Minimalist Geometric Logo */}
        <button
          type="button"
          onClick={() => onSelectTab("resumen")}
          className="flex items-center gap-3 cursor-pointer text-left"
        >
          <div className="w-9 h-9 rounded-lg bg-[#EA580C] flex items-center justify-center text-white shadow-sm">
            <svg
              className="w-5 h-5"
              fill="none"
              stroke="currentColor"
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth="2"
              viewBox="0 0 24 24"
            >
              <path d="M5 17h14v-5l-2.5-5h-9L5 12v5z" />
              <circle cx="7.5" cy="17.5" r="1.5" />
              <circle cx="16.5" cy="17.5" r="1.5" />
            </svg>
          </div>
          <span className="font-display font-bold text-lg tracking-tight text-stone-900">
            Andes Motor
          </span>
        </button>

        {/* Center: 4 Horizontal Tabs (Desktop) */}
        <nav className="hidden md:flex items-center gap-8 h-16">
          {TABS.map((tab) => {
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => onSelectTab(tab.id)}
                className={`h-full flex items-center border-b-2 font-display text-sm transition-colors cursor-pointer ${
                  isActive
                    ? "border-[#EA580C] text-stone-900 font-semibold"
                    : "border-transparent text-stone-500 hover:text-stone-900 font-medium"
                }`}
              >
                {tab.label}
              </button>
            );
          })}
        </nav>

        {/* Right: Action Buttons */}
        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={onToggleDrawer}
            className="inline-flex items-center gap-2 px-3.5 sm:px-4 py-2 rounded-lg bg-[#EA580C] hover:bg-[#C2410C] text-white font-display font-medium text-sm transition-colors shadow-sm cursor-pointer"
          >
            <span className="material-symbols-outlined text-[18px]">chat</span>
            <span>Agente Técnico</span>
          </button>
          <button
            type="button"
            onClick={onNewQuery}
            className="hidden sm:inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg border border-[#E7E5E4] bg-white hover:bg-stone-50 text-stone-700 font-display font-medium text-sm transition-colors cursor-pointer"
          >
            <span className="material-symbols-outlined text-[18px] text-stone-500">
              add
            </span>
            <span>Nueva consulta</span>
          </button>
        </div>
      </div>

      {/* Mobile Tabs */}
      <nav className="flex md:hidden items-center gap-4 px-4 overflow-x-auto border-t border-[#E7E5E4]/70">
        {TABS.map((tab) => {
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => onSelectTab(tab.id)}
              className={`py-2.5 whitespace-nowrap border-b-2 font-display text-xs transition-colors cursor-pointer ${
                isActive
                  ? "border-[#EA580C] text-stone-900 font-semibold"
                  : "border-transparent text-stone-500 font-medium"
              }`}
            >
              {tab.label}
            </button>
          );
        })}
      </nav>
    </header>
  );
}
