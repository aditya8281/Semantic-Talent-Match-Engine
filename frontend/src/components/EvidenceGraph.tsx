import type { EvidenceGraphInfo, EvidenceNode } from "@/api/client";

interface EvidenceGraphProps {
  data: EvidenceGraphInfo;
}

const TYPE_ICONS: Record<string, string> = {
  section: "📄",
  entity: "◆",
  inference: "→",
  warning: "⚠",
  technology: "⚙",
  evidence: "📎",
};

function NodeRow({ node, depth = 0 }: { node: EvidenceNode; depth?: number }) {
  const icon = TYPE_ICONS[node.type] ?? "•";
  const hasChildren = node.children && node.children.length > 0;

  return (
    <li className="not-prose">
      <div
        className="flex items-start gap-2 py-1 px-1 rounded hover:bg-ink-700/50 transition-colors"
        style={{ paddingLeft: `${12 + depth * 16}px` }}
      >
        <span className="flex-shrink-0 w-4 text-center text-[10px] leading-5" aria-hidden="true">
          {icon}
        </span>
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <span className="text-[11px] font-medium text-ink-100 leading-5">{node.label}</span>
            {node.confidence != null && node.type !== "section" && (
              <span
                className={`text-[9px] font-medium px-1 py-0.5 rounded ${
                  node.confidence >= 0.7
                    ? "bg-emerald-900/40 text-emerald-300"
                    : node.confidence >= 0.4
                      ? "bg-amber-900/30 text-amber-300"
                      : "bg-red-900/30 text-red-300"
                }`}
              >
                {Math.round(node.confidence * 100)}%
              </span>
            )}
          </div>
          {node.evidence_text && (
            <p className="text-[10px] text-ink-300 leading-relaxed mt-0.5 line-clamp-2">
              {node.evidence_text}
            </p>
          )}
          {node.source && (
            <p className="text-[9px] text-ink-400 mt-0.5 truncate font-mono">
              src: {node.source}
            </p>
          )}
        </div>
      </div>
      {hasChildren && (
        <ul className="space-y-0.5">
          {node.children.map((child) => (
            <NodeRow key={child.id} node={child} depth={depth + 1} />
          ))}
        </ul>
      )}
    </li>
  );
}

export default function EvidenceGraph({ data }: EvidenceGraphProps) {
  if (!data.nodes || data.nodes.length === 0) return null;

  // Build a root-node list: nodes whose id is in root_nodes, or all orphans
  const rootSet = new Set(data.root_nodes);
  const roots = data.nodes.filter((n) => rootSet.has(n.id));
  const orphans =
    roots.length === 0
      ? data.nodes
      : data.nodes.filter((n) => !rootSet.has(n.id) && !data.nodes.some((p) => p.children.some((c) => c.id === n.id)));

  return (
    <details className="group">
      <summary className="text-xs font-semibold text-ink-300 cursor-pointer hover:text-ink-100 select-none">
        <span className="inline-flex items-center gap-2">
          <span>Traceability</span>
          <span className="text-[10px] font-normal text-ink-400">
            {data.entity_count} entities · {data.inference_count} inferences
          </span>
        </span>
      </summary>
      <div className="mt-2 bg-ink-700/50 rounded-lg border border-ink-600 p-2 max-h-96 overflow-y-auto">
        <ul className="space-y-0.5">
          {roots.map((node) => (
            <NodeRow key={node.id} node={node} />
          ))}
          {orphans.map((node) => (
            <NodeRow key={node.id} node={node} />
          ))}
        </ul>
      </div>
    </details>
  );
}
