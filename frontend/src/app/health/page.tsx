"use client";

import { useEffect, useState, useCallback } from "react";
import { fetchHealth, type HealthResponse } from "@/api/client";

interface StatusCardProps {
  label: string;
  ok: boolean;
  detail: string;
}

function StatusCard({ label, ok, detail }: StatusCardProps) {
  return (
    <div
      className={`flex items-center gap-3 rounded-xl border p-4 transition-colors animate-fadeIn ${
        ok
          ? "bg-emerald-900/20 border-emerald-700/40"
          : "bg-red-900/30 border-red-700/50"
      }`}
    >
      <span
        className={`flex-shrink-0 w-3 h-3 rounded-full ${ok ? "bg-emerald-400" : "bg-red-400"}`}
        aria-hidden="true"
      />
      <div className="min-w-0">
        <p className="text-sm font-medium text-ink-50">{label}</p>
        <p className="text-xs text-ink-300 truncate">{detail}</p>
      </div>
    </div>
  );
}

function CircuitState({ name, state }: { name: string; state: unknown }) {
  const closed = state === "closed";
  return (
    <div
      className={`flex items-center gap-3 rounded-xl border p-4 transition-colors ${
        closed
          ? "bg-emerald-900/20 border-emerald-700/40"
          : "bg-yellow-900/30 border-yellow-700/40"
      }`}
    >
      <span
        className={`flex-shrink-0 w-3 h-3 rounded-full ${closed ? "bg-emerald-400" : "bg-yellow-400"}`}
        aria-hidden="true"
      />
      <div className="min-w-0">
        <p className="text-sm font-medium text-ink-50">{name}</p>
        <p className="text-xs text-ink-300">
          State: <code className="text-ink-100">{String(state)}</code>
        </p>
      </div>
    </div>
  );
}

export default function HealthPage() {
  const [data, setData] = useState<HealthResponse | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await fetchHealth();
      setData(res);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to fetch health");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <main className="max-w-4xl mx-auto px-4 py-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-10">
        <div>
          <h1 className="text-2xl font-bold text-ink-50 text-balance">System Health</h1>
          <p className="text-base text-ink-200 mt-1 [text-wrap:pretty]">Backend service status and model availability</p>
        </div>
        <button
          onClick={load}
          disabled={loading}
          className="px-4 py-2 text-sm font-medium text-ink-50 bg-silk-600 rounded-lg hover:bg-silk-500 disabled:bg-ink-600 disabled:text-ink-400 disabled:cursor-not-allowed transition-colors"
        >
          {loading ? "Refreshing…" : "Refresh"}
        </button>
      </div>

      {/* Loading */}
      {loading && !data && (
        <div className="space-y-4" role="status" aria-live="polite">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-[72px] bg-ink-700 rounded-xl animate-pulse" />
          ))}
        </div>
      )}

      {/* Error */}
      {error && !data && (
        <div className="p-6 bg-red-900/30 border border-red-700/50 rounded-xl text-center">
          <p className="text-sm text-red-300 mb-3">{error}</p>
          <button
            onClick={load}
            className="px-5 py-2 text-sm font-medium text-ink-50 bg-red-700 rounded-lg hover:bg-red-600 transition-colors"
          >
            Retry
          </button>
        </div>
      )}

      {data && (
        <>
          {/* Overall status */}
          <div
            className={`mb-6 p-4 rounded-xl border animate-fadeIn ${
              data.status === "ok"
                ? "bg-emerald-900/20 border-emerald-700/40"
                : "bg-red-900/30 border-red-700/50"
            }`}
          >
            <div className="flex items-center gap-3">
              <span
                className={`w-4 h-4 rounded-full ${
                  data.status === "ok" ? "bg-emerald-400" : "bg-red-400"
                }`}
                aria-hidden="true"
              />
              <div>
                <p className="text-sm font-semibold text-ink-50">
                  {data.status === "ok" ? "All Systems Operational" : "System Degraded"}
                </p>
                <p className="text-xs text-ink-300">
                  {data.models_loaded ? "Models loaded" : "Models not loaded"}
                  &nbsp;&middot;&nbsp;
                  {data.llm_available ? "LLM available" : "LLM unavailable"}
                </p>
              </div>
            </div>
          </div>

          {/* Status grid */}
          <h2 className="text-sm font-semibold text-ink-50 mb-4">
            Components
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-10">
            <StatusCard
              label="Dense Index"
              ok={data.index_size > 0}
              detail={`${data.index_size.toLocaleString()} vectors`}
            />
            <StatusCard
              label="Models"
              ok={data.models_loaded}
              detail={data.models_loaded ? "Loaded and ready" : "Not loaded"}
            />
            <StatusCard
              label="Local LLM"
              ok={data.llm_available}
              detail={data.llm_available ? "Available for explanations" : "Not loaded"}
            />
            <StatusCard
              label="API Status"
              ok={data.status === "ok"}
              detail={`Status: ${data.status}`}
            />
          </div>

          {/* Circuit breaker */}
          {data.circuit_breaker && Object.keys(data.circuit_breaker).length > 0 && (
            <>
              <h2 className="text-sm font-semibold text-ink-50 mb-4">
                Circuit Breaker
              </h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {Object.entries(data.circuit_breaker).map(([key, val]) => (
                  <CircuitState key={key} name={key} state={val} />
                ))}
              </div>
            </>
          )}

          {/* Timestamp notice */}
          <p className="mt-8 text-xs text-ink-400 text-center">
            Data fetched on page load &middot; Press Refresh to update
          </p>
        </>
      )}
    </main>
  );
}
