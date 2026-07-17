interface SkillMatchPanelProps {
  matched: string[];
  gaps: string[];
  related?: string[] | null;
}

export default function SkillMatchPanel({ matched, gaps, related }: SkillMatchPanelProps) {
  const hasAny = matched.length > 0 || (related && related.length > 0) || gaps.length > 0;
  if (!hasAny) return null;

  return (
    <div className="space-y-3">
      {/* Matched */}
      {matched.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold uppercase tracking-wider text-green-700 mb-1.5">
            Matched Skills ({matched.length})
          </h4>
          <div className="flex flex-wrap gap-1.5">
            {matched.map((skill) => (
              <span
                key={`matched-${skill}`}
                className="inline-block px-2.5 py-1 text-xs font-medium bg-green-100 text-green-800 rounded-full"
              >
                {skill}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Related / synergistic */}
      {related && related.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold uppercase tracking-wider text-teal-700 mb-1.5">
            Related Skills ({related.length})
          </h4>
          <div className="flex flex-wrap gap-1.5">
            {related.map((skill) => (
              <span
                key={`related-${skill}`}
                className="inline-block px-2.5 py-1 text-xs font-medium bg-teal-50 text-teal-700 border border-teal-200 rounded-full"
              >
                ~ {skill}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Gaps */}
      {gaps.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold uppercase tracking-wider text-red-700 mb-1.5">
            Missing Skills ({gaps.length})
          </h4>
          <div className="flex flex-wrap gap-1.5">
            {gaps.map((skill) => (
              <span
                key={`gap-${skill}`}
                className="inline-block px-2.5 py-1 text-xs font-medium bg-red-50 text-red-700 border border-red-200 rounded-full"
              >
                {skill}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
