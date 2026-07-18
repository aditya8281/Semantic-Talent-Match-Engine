interface CompatibilityGaugeProps {
  score: number;
}

export default function CompatibilityGauge({ score }: CompatibilityGaugeProps) {
  const pct = Math.min(100, Math.max(0, Math.round(score * 100)));
  const color =
    pct >= 70 ? "#34d399" : pct >= 40 ? "#facc15" : "#f87171";
  const textColor =
    pct >= 70 ? "text-emerald-400" : pct >= 40 ? "text-yellow-400" : "text-red-400";

  // Circle geometry
  const radius = 52;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (pct / 100) * circumference;

  return (
    <div className="flex flex-col items-center">
      <div className="relative w-[140px] h-[140px]">
        <svg
          className="w-full h-full -rotate-90"
          viewBox="0 0 120 120"
          role="img"
          aria-label={`Compatibility score: ${pct}%`}
        >
          {/* Background track */}
          <circle
            cx="60"
            cy="60"
            r={radius}
            fill="none"
            stroke="#2a2a35"
            strokeWidth="8"
          />
          {/* Score arc */}
          <circle
            cx="60"
            cy="60"
            r={radius}
            fill="none"
            stroke={color}
            strokeWidth="8"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            className="transition-all duration-700 ease-out"
          />
        </svg>
        {/* Center text */}
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className={`text-3xl font-bold ${textColor}`}>{pct}%</span>
          <span className="text-xs text-ink-300 -mt-0.5">Match</span>
        </div>
      </div>
    </div>
  );
}
