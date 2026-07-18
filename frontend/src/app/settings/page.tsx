"use client";

import { useEffect, useState, useCallback, useRef } from "react";
import {
  fetchSettings,
  updateSettings,
  fetchLlmStatus,
  pullOllamaModel,
  activateLlmModel,
  type SettingsResponse,
  type LlmStatusResponse,
} from "@/api/client";
import ErrorMessage from "@/components/ErrorMessage";

type Tab = "general" | "llm";

export default function SettingsPage() {
  const [tab, setTab] = useState<Tab>("general");
  const [settings, setSettings] = useState<SettingsResponse | null>(null);
  const [llmStatus, setLlmStatus] = useState<LlmStatusResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [pulling, setPulling] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [pullName, setPullName] = useState("");
  const abortRef = useRef<AbortController | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [s, llm] = await Promise.all([fetchSettings(), fetchLlmStatus()]);
      setSettings(s);
      setLlmStatus(llm);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to load settings");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handlePull = useCallback(async () => {
    const name = pullName.trim();
    if (!name) return;
    setPulling(true);
    setError("");
    setSuccess("");
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    try {
      const result = await pullOllamaModel(name, controller.signal);
      setSuccess(`"${result.model}" pulled successfully`);
      setPullName("");
      // Refresh LLM status to show new model
      const llm = await fetchLlmStatus();
      setLlmStatus(llm);
    } catch (e: unknown) {
      if (e instanceof DOMException && e.name === "AbortError") return;
      setError(e instanceof Error ? e.message : "Pull failed");
    } finally {
      setPulling(false);
    }
  }, [pullName]);

  const handleActivate = useCallback(
    async (backend: string, model: string) => {
      setSaving(true);
      setError("");
      setSuccess("");
      try {
        const result = await activateLlmModel(backend, model);
        setSuccess(`Switched to ${result.backend}: ${result.model}`);
        const [s, llm] = await Promise.all([fetchSettings(), fetchLlmStatus()]);
        setSettings(s);
        setLlmStatus(llm);
      } catch (e: unknown) {
        setError(e instanceof Error ? e.message : "Activation failed");
      } finally {
        setSaving(false);
      }
    },
    [],
  );

  const handleUseLlmToggle = useCallback(async (useIt: boolean) => {
    setSaving(true);
    setError("");
    setSuccess("");
    try {
      const updated = await updateSettings({ use_local_llm: useIt });
      setSettings(updated);
      setSuccess(`Local LLM ${useIt ? "enabled" : "disabled"}`);
      const llm = await fetchLlmStatus();
      setLlmStatus(llm);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed");
    } finally {
      setSaving(false);
    }
  }, []);

  return (
    <main className="max-w-4xl mx-auto px-4 py-8">
      <header className="mb-8">
        <h1 className="text-2xl font-bold text-ink-50 text-balance">Settings</h1>
        <p className="text-base text-ink-200 mt-1 [text-wrap:pretty]">
          Runtime configuration, LLM management, and system preferences
        </p>
      </header>

      {/* Tabs */}
      <div className="flex gap-1 bg-ink-700 rounded-lg p-1 w-fit mb-6" role="tablist">
        <button
          role="tab"
          aria-selected={tab === "general"}
          onClick={() => setTab("general")}
          className={`px-4 py-2 text-sm font-medium rounded-md transition-all ${
            tab === "general"
              ? "bg-ink-800 text-silk-300 shadow-sm"
              : "text-ink-200 hover:text-ink-50"
          }`}
        >
          General
        </button>
        <button
          role="tab"
          aria-selected={tab === "llm"}
          onClick={() => setTab("llm")}
          className={`px-4 py-2 text-sm font-medium rounded-md transition-all ${
            tab === "llm"
              ? "bg-ink-800 text-silk-300 shadow-sm"
              : "text-ink-200 hover:text-ink-50"
          }`}
        >
          LLM
        </button>
      </div>

      {/* Messages */}
      {error && (
        <div className="mb-4">
          <ErrorMessage message={error} onDismiss={() => setError("")} />
        </div>
      )}
      {success && (
        <div className="mb-4 p-3 bg-emerald-900/20 border border-emerald-700/40 rounded-lg text-sm text-emerald-300">
          {success}
          <button
            onClick={() => setSuccess("")}
            className="ml-3 text-emerald-400 hover:text-emerald-200"
            aria-label="Dismiss"
          >
            ×
          </button>
        </div>
      )}

      {/* Loading */}
      {loading && (
        <div className="space-y-3" role="status">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-12 bg-ink-700 rounded-lg animate-pulse" />
          ))}
        </div>
      )}

      {!loading && tab === "general" && settings && (
        <div className="space-y-6">
          {/* System info (read-only) */}
          <section>
            <h2 className="text-sm font-semibold text-ink-50 mb-3">System</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <ConfigField label="Embedding Model" value={settings.embedding_model} readOnly />
              <ConfigField label="Cross-Encoder" value={settings.cross_encoder_model} readOnly />
              <ConfigField label="FAISS Index" value={settings.faiss_index_path} readOnly />
              <ConfigField label="FAISS Type" value={settings.faiss_index_type} readOnly />
              <ConfigField label="Server" value={`${settings.host}:${settings.port}`} readOnly />
              <ConfigField label="Log Level" value={settings.log_level} readOnly />
              <ConfigField label="Random Seed" value={String(settings.random_seed)} readOnly />
            </div>
          </section>

          {/* Runtime config */}
          <section>
            <h2 className="text-sm font-semibold text-ink-50 mb-3">Runtime</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <ConfigField
                label="Top-K Retrieve"
                value={String(settings.top_k_retrieve)}
                readOnly
              />
              <ConfigField
                label="Top-K Rerank"
                value={String(settings.top_k_rerank)}
                readOnly
              />
              <ConfigField label="BM25 k1" value={String(settings.bm25_k1)} readOnly />
              <ConfigField label="BM25 b" value={String(settings.bm25_b)} readOnly />
              <ConfigField label="BM25 delta" value={String(settings.bm25_delta)} readOnly />
              <ConfigField label="CE Batch Size" value={String(settings.ce_batch_size)} readOnly />
            </div>
            <p className="text-xs text-ink-400 mt-2">
              Most runtime settings require a server restart to take effect.
              Use <code className="text-ink-200">.env</code> for persistent changes.
            </p>
          </section>

          {/* LLM summary card */}
          <section>
            <h2 className="text-sm font-semibold text-ink-50 mb-3">Local LLM</h2>
            <div className="bg-ink-800 border border-ink-600 rounded-xl p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-ink-200">
                    Status:{" "}
                    <span
                      className={
                        settings.use_local_llm ? "text-emerald-400" : "text-ink-400"
                      }
                    >
                      {settings.use_local_llm ? "Enabled" : "Disabled"}
                    </span>
                  </p>
                  <p className="text-xs text-ink-400 mt-0.5">
                    Backend: {settings.llm_backend} &middot; Model: {settings.llm_model}
                  </p>
                </div>
                <button
                  onClick={() => handleUseLlmToggle(!settings.use_local_llm)}
                  disabled={saving}
                  className={`px-4 py-1.5 text-sm font-medium rounded-lg transition-colors ${
                    settings.use_local_llm
                      ? "bg-red-900/40 text-red-300 border border-red-700/50 hover:bg-red-800/50"
                      : "bg-emerald-900/40 text-emerald-300 border border-emerald-700/50 hover:bg-emerald-800/50"
                  }`}
                >
                  {settings.use_local_llm ? "Disable" : "Enable"}
                </button>
              </div>
            </div>
          </section>
        </div>
      )}

      {!loading && tab === "llm" && (
        <div className="space-y-6">
          {/* Ollama status */}
          <section>
            <h2 className="text-sm font-semibold text-ink-50 mb-3">Ollama</h2>
            <div
              className={`rounded-xl border p-4 ${
                llmStatus?.ollama_available
                  ? "bg-emerald-900/20 border-emerald-700/40"
                  : "bg-red-900/30 border-red-700/50"
              }`}
            >
              <div className="flex items-center gap-3">
                <span
                  className={`w-3 h-3 rounded-full ${
                    llmStatus?.ollama_available ? "bg-emerald-400" : "bg-red-400"
                  }`}
                />
                <p className="text-sm text-ink-200">
                  {llmStatus?.ollama_available
                    ? "Ollama is running"
                    : "Ollama not found — install it from ollama.com"}
                </p>
              </div>
            </div>
          </section>

          {/* Installed models */}
          <section>
            <h2 className="text-sm font-semibold text-ink-50 mb-3">
              Installed Models
            </h2>
            {llmStatus?.installed_models && llmStatus.installed_models.length > 0 ? (
              <div className="space-y-2">
                {llmStatus.installed_models.map((m) => {
                  const isActive =
                    llmStatus.current_backend === "ollama" &&
                    m.name === llmStatus.ollama_model;
                  return (
                    <div
                      key={m.name}
                      className={`flex items-center justify-between rounded-xl border p-3 transition-colors ${
                        isActive
                          ? "bg-silk-500/10 border-silk-600/50"
                          : "bg-ink-800 border-ink-600 hover:border-ink-500"
                      }`}
                    >
                      <div className="flex items-center gap-3">
                        <input
                          type="radio"
                          name="ollama-model"
                          checked={isActive}
                          onChange={() => handleActivate("ollama", m.name)}
                          disabled={saving}
                          className="accent-silk-500"
                        />
                        <div>
                          <p className="text-sm font-medium text-ink-50">{m.name}</p>
                          <p className="text-xs text-ink-400">{m.size}</p>
                        </div>
                      </div>
                      {isActive && (
                        <span className="text-xs font-medium text-silk-400 bg-silk-500/10 px-2 py-0.5 rounded-full">
                          Active
                        </span>
                      )}
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="p-6 bg-ink-800 border border-ink-600 rounded-xl text-center">
                <p className="text-sm text-ink-400">
                  {llmStatus?.ollama_available
                    ? "No models installed yet. Pull one below."
                    : "Start Ollama to see installed models."}
                </p>
              </div>
            )}
          </section>

          {/* Pull model */}
          <section>
            <h2 className="text-sm font-semibold text-ink-50 mb-3">
              Pull a Model
            </h2>
            <div className="flex gap-3">
              <input
                type="text"
                value={pullName}
                onChange={(e) => setPullName(e.target.value)}
                placeholder="e.g. qwen3:8b, llama3.2:3b, mistral:7b"
                disabled={pulling || !llmStatus?.ollama_available}
                className="flex-1 p-3 bg-ink-900 border border-ink-600 rounded-lg focus:outline-none focus:ring-2 focus:ring-silk-500 text-sm text-ink-50 placeholder-ink-400"
              />
              <button
                onClick={handlePull}
                disabled={pulling || !pullName.trim() || !llmStatus?.ollama_available}
                className="px-6 py-2.5 bg-silk-600 text-ink-50 rounded-lg font-medium text-sm disabled:bg-ink-600 disabled:text-ink-400 disabled:cursor-not-allowed hover:bg-silk-500 transition-colors"
              >
                {pulling ? "Pulling…" : "Pull"}
              </button>
            </div>
            <p className="text-xs text-ink-400 mt-2">
              Downloads may take a few minutes depending on model size. Pull progress
              is not shown — wait for completion.
            </p>
          </section>

          {/* Transformers fallback */}
          <section>
            <h2 className="text-sm font-semibold text-ink-50 mb-3">
              HuggingFace (Transformers)
            </h2>
            <div
              className={`rounded-xl border p-3 flex items-center justify-between ${
                llmStatus?.current_backend === "transformers"
                  ? "bg-silk-500/10 border-silk-600/50"
                  : "bg-ink-800 border-ink-600"
              }`}
            >
              <div className="flex items-center gap-3">
                <input
                  type="radio"
                  name="llm-backend"
                  checked={llmStatus?.current_backend === "transformers"}
                  onChange={() =>
                    handleActivate("transformers", settings?.llm_model || "")
                  }
                  disabled={saving}
                  className="accent-silk-500"
                />
                <div>
                  <p className="text-sm font-medium text-ink-50">
                    {settings?.llm_model || "Qwen/Qwen2.5-1.5B-Instruct"}
                  </p>
                  <p className="text-xs text-ink-400">
                    ~3GB, lazy-loaded on first /explain request
                  </p>
                </div>
              </div>
              {llmStatus?.current_backend === "transformers" && (
                <span className="text-xs font-medium text-silk-400 bg-silk-500/10 px-2 py-0.5 rounded-full">
                  Active
                </span>
              )}
            </div>
          </section>
        </div>
      )}
    </main>
  );
}

// ── Config field component ──────────────────────────────────────────────────

function ConfigField({
  label,
  value,
  readOnly = false,
}: {
  label: string;
  value: string;
  readOnly?: boolean;
}) {
  return (
    <div className="bg-ink-800 border border-ink-600 rounded-xl p-3">
      <p className="text-xs text-ink-400 mb-0.5">{label}</p>
      <p className="text-sm font-mono text-ink-100 truncate">
        {readOnly ? value : value}
      </p>
    </div>
  );
}
