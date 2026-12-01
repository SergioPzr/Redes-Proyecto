export default function StatusBadge({ estado }) {
  const normalized = (estado || "").toLowerCase();

  let badgeClasses =
    "bg-stone-100 text-stone-700 border-stone-200/80";
  let dotClasses = "bg-stone-500";

  if (normalized.includes("proceso")) {
    badgeClasses = "bg-amber-50 text-amber-700 border-amber-200/60";
    dotClasses = "bg-amber-500";
  } else if (normalized.includes("inspecci")) {
    badgeClasses = "bg-sky-50 text-sky-700 border-sky-200/60";
    dotClasses = "bg-sky-500";
  } else if (normalized.includes("complet")) {
    badgeClasses = "bg-emerald-50 text-emerald-700 border-emerald-200/60";
    dotClasses = "bg-emerald-500";
  } else if (normalized.includes("agend")) {
    badgeClasses = "bg-orange-50 text-orange-700 border-orange-200/60";
    dotClasses = "bg-[#EA580C]";
  } else if (normalized.includes("cancel")) {
    badgeClasses = "bg-red-50 text-red-700 border-red-200/70";
    dotClasses = "bg-red-500";
  }

  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium border ${badgeClasses}`}
    >
      <span className={`w-1.5 h-1.5 rounded-full ${dotClasses}`} />
      {estado || "Agendado"}
    </span>
  );
}
