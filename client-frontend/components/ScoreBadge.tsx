interface ScoreBadgeProps {
  label: string;
  score: number;
  subtitle: string;
}

export function ScoreBadge({ label, score, subtitle }: ScoreBadgeProps) {
  const clamped = Math.max(0, Math.min(100, score));
  const radius = 26;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference - (clamped / 100) * circumference;

  const toneClass =
    clamped >= 80
      ? "stroke-emerald-600 text-emerald-700"
      : clamped >= 60
      ? "stroke-indigo-600 text-indigo-700"
      : "stroke-amber-600 text-amber-700";

  return (
    <div className="flex items-center gap-4 rounded-xl border border-slate-200 bg-slate-50/70 p-4">
      <div className="relative flex h-16 w-16 shrink-0 items-center justify-center">
        <svg className="h-16 w-16 -rotate-90" viewBox="0 0 64 64" aria-hidden="true">
          <circle
            cx="32"
            cy="32"
            r={radius}
            fill="none"
            stroke="#e2e8f0"
            strokeWidth="6"
          />
          <circle
            cx="32"
            cy="32"
            r={radius}
            fill="none"
            strokeWidth="6"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={dashOffset}
            className={toneClass}
          />
        </svg>
        <span className={`absolute text-sm font-bold ${toneClass.split(" ")[1]}`}>
          {clamped}%
        </span>
      </div>
      <div>
        <p className="text-sm font-semibold text-slate-900">{label}</p>
        <p className="text-xs text-slate-600">{subtitle}</p>
      </div>
    </div>
  );
}
