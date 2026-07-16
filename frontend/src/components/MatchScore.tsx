interface MatchScoreProps {
  score: number;
}

export default function MatchScore({ score }: MatchScoreProps) {
  const pct = Math.min(100, Math.max(0, Math.round(score * 100)));
  const color =
    pct >= 70 ? "bg-green-500" : pct >= 40 ? "bg-yellow-500" : "bg-red-500";
  const textColor =
    pct >= 70 ? "text-green-700" : pct >= 40 ? "text-yellow-700" : "text-red-700";

  return (
    <div className="flex items-center gap-3">
      <div className="flex-1 h-3 rounded-full overflow-hidden bg-gray-200">
        <div
          className={`h-full rounded-full transition-all duration-500 ${color}`}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className={`text-sm font-bold ${textColor}`}>
        {pct}%
      </span>
    </div>
  );
}
