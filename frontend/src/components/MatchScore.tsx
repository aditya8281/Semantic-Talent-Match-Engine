interface MatchScoreProps {
  score: number;
}

export default function MatchScore({ score }: MatchScoreProps) {
  const pct = Math.min(100, Math.max(0, Math.round(score * 100)));
  const barColor =
    pct >= 70 ? "bg-emerald-400" : pct >= 40 ? "bg-yellow-400" : "bg-red-400";
  const textColor =
    pct >= 70 ? "text-emerald-400" : pct >= 40 ? "text-yellow-400" : "text-red-400";

  const label = pct >= 70 ? "Good" : pct >= 40 ? "Fair" : "Poor";

  return (
    <div className="flex items-center gap-3">
      <div
        role="progressbar"
        aria-valuenow={pct}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={`Match score: ${pct}% (${label})`}
        className="flex-1 h-3 rounded-full overflow-hidden bg-ink-600"
      >
        <div
          className={`h-full rounded-full transition-all duration-500 ${barColor}`}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className={`text-sm font-bold tabular-nums ${textColor}`} aria-hidden="true">
        {pct}%
      </span>
      <span className="sr-only">{label} — {pct}% match</span>
    </div>
  );
}
