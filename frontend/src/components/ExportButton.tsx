"use client";

import { DownloadIcon } from "./Icons";

interface ExportButtonProps {
  data: Record<string, unknown>;
  filename?: string;
  label?: string;
}

export default function ExportButton({
  data,
  filename = "analysis.json",
  label = "Export JSON",
}: ExportButtonProps) {
  const handleExport = () => {
    const json = JSON.stringify(data, null, 2);
    const blob = new Blob([json], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <button
      onClick={handleExport}
      className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-ink-200 bg-ink-700 border border-ink-600 rounded-lg hover:bg-ink-600 hover:text-ink-50 transition-colors"
      title={`Download ${filename}`}
    >
      <DownloadIcon className="w-3.5 h-3.5" />
      {label}
    </button>
  );
}
