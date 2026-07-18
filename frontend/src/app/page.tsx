"use client";

import { useState, useCallback, useRef } from "react";
import SearchBar from "@/components/SearchBar";
import ResultList from "@/components/ResultList";
import ResumeUpload from "@/components/ResumeUpload";
import ErrorMessage from "@/components/ErrorMessage";
import { searchResumes, rankResumes, analyzeResume, type CandidateResult, ApiError, type AnalyzeResponse } from "@/api/client";
import { RefreshIcon, SearchIcon, DocumentIcon } from "@/components/Icons";

function EmptyState() {
  return (
    <div className="mt-10 text-center py-12 px-4">
      <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-ink-700 mb-4">
        <SearchIcon className="w-8 h-8 text-ink-300" />
      </div>
      <h3 className="text-lg font-semibold text-ink-100 mb-2">Find the best talent</h3>
      <p className="text-base text-ink-200 max-w-md mx-auto [text-wrap:pretty]">
        Paste a job description above to search through candidates. Results include
        compatibility scores, skill matches, and detailed explanations.
      </p>
      <div className="mt-6 flex items-center justify-center gap-2 text-xs text-ink-300">
        <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-ink-700 rounded-full">
          Min 10 characters
        </span>
        <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-ink-700 rounded-full">
          Up to 50 results
        </span>
      </div>
    </div>
  );
}

function LoadingSkeleton() {
  return (
    <div className="mt-8" role="status" aria-live="polite">
      <div className="flex flex-col items-center gap-3 mb-6">
        <div className="w-6 h-6 border-2 border-silk-500 border-t-transparent rounded-full animate-spin" />
        <span className="text-sm text-ink-200">Searching candidates…</span>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="p-4 bg-ink-800 rounded-xl border border-ink-600">
            <div className="flex items-center gap-2 mb-3">
              <div className="w-6 h-6 bg-ink-600 rounded-full" />
              <div className="h-4 bg-ink-600 rounded w-24" />
            </div>
            <div className="h-3 bg-ink-600 rounded w-full mb-2" />
            <div className="h-3 bg-ink-600 rounded w-3/4 mb-2" />
            <div className="h-3 bg-ink-600 rounded w-1/2" />
          </div>
        ))}
      </div>
    </div>
  );
}

export default function Home() {
  const [results, setResults] = useState<CandidateResult[]>([]);
  const [allFetched, setAllFetched] = useState<CandidateResult[]>([]);
  const [latencyMs, setLatencyMs] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [errorType, setErrorType] = useState<string>("");
  const [lastQuery, setLastQuery] = useState("");
  const [visibleCount, setVisibleCount] = useState(10);
  const [hasSearched, setHasSearched] = useState(false);
  const [reRanking, setReRanking] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  // Quick upload state
  const [uploadFiles, setUploadFiles] = useState<File[]>([]);
  const [quickJd, setQuickJd] = useState("");
  const [quickResult, setQuickResult] = useState<AnalyzeResponse | null>(null);
  const [quickLoading, setQuickLoading] = useState(false);

  const handleSearch = useCallback(async (query: string) => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setError("");
    setErrorType("");
    setResults([]);
    setAllFetched([]);
    setLastQuery(query);
    setVisibleCount(10);
    setLoading(true);
    setHasSearched(true);

    try {
      const res = await searchResumes(query, 30, controller.signal);
      if (controller.signal.aborted) return;

      setAllFetched(res.results ?? []);
      setResults((res.results ?? []).slice(0, 10));
      setLatencyMs(res.latency_ms);
    } catch (e: unknown) {
      if (e instanceof DOMException && e.name === "AbortError") return;
      const is429 = e instanceof ApiError && e.isRateLimit;
      const isServer = e instanceof ApiError && e.isServerError;
      const isNetwork = e instanceof TypeError && e.message.includes("fetch");
      if (is429) setErrorType("rate-limit");
      else if (isServer) setErrorType("server");
      else if (isNetwork) setErrorType("network");
      else setErrorType("generic");
      setError(e instanceof Error ? e.message : "Search failed");
    } finally {
      setLoading(false);
    }
  }, []);

  const handleQuickAnalyze = useCallback(async () => {
    if (uploadFiles.length === 0 || quickJd.trim().length < 10 || quickLoading) return;
    setQuickLoading(true);
    setQuickResult(null);
    try {
      const res = await analyzeResume(uploadFiles[0]!, quickJd.trim());
      setQuickResult(res);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Quick analysis failed");
      setErrorType("generic");
    } finally {
      setQuickLoading(false);
    }
  }, [uploadFiles, quickJd, quickLoading]);

  const handleShowMore = useCallback(() => {
    const next = visibleCount + 10;
    setResults(allFetched.slice(0, next));
    setVisibleCount(next);
  }, [visibleCount, allFetched]);

  const handleReRank = useCallback(async () => {
    if (allFetched.length === 0) return;
    setReRanking(true);
    try {
      const ids = allFetched.map((r) => r.resume_id);
      const res = await rankResumes(lastQuery, ids, allFetched.length);
      if (!res.results) return;
      setAllFetched(res.results);
      setResults(res.results.slice(0, visibleCount));
    } catch {
      // silently fail — results stay as-is
    } finally {
      setReRanking(false);
    }
  }, [allFetched, lastQuery, visibleCount]);

  const handleRetry = useCallback(() => {
    if (lastQuery) handleSearch(lastQuery);
  }, [lastQuery, handleSearch]);

  const totalAvailable = allFetched.length;
  const hasMore = visibleCount < totalAvailable;

  return (
    <main className="max-w-4xl mx-auto px-4 py-8">
      {/* Header */}
      <header className="mb-8">
        <h1 className="text-2xl font-bold text-ink-50 text-balance">Semantic Talent Match</h1>
        <p className="text-base text-ink-200 mt-1 [text-wrap:pretty]">
          AI-powered resume matching &mdash; paste a job description to find the best candidates
        </p>
      </header>

      {/* ── Search Section ── */}
      <section className="mb-8">
        <SearchBar onSearch={handleSearch} loading={loading} />
      </section>

      {/* ── Quick Upload + Analyze ── */}
      <section className="mb-10 bg-ink-800 rounded-xl border border-ink-600 p-5 animate-fadeIn">
        <div className="flex items-center gap-2 mb-4">
          <DocumentIcon className="w-4 h-4 text-silk-400" />
          <h2 className="text-sm font-semibold text-ink-50">Quick Resume Check</h2>
          <span className="text-[10px] text-ink-300 ml-auto">Upload and analyze against any JD</span>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <ResumeUpload
            files={uploadFiles}
            onFiles={setUploadFiles}
            disabled={quickLoading}
          />
          <div>
            <label htmlFor="quick-jd" className="block text-xs font-medium text-ink-200 mb-1">
              Job Description
            </label>
            <textarea
              id="quick-jd"
              value={quickJd}
              onChange={(e) => setQuickJd(e.target.value)}
              placeholder="Paste JD to check against&hellip;"
              className="w-full h-24 p-2.5 bg-ink-900 border border-ink-600 rounded-lg resize-y text-sm text-ink-50 placeholder-ink-400 focus:outline-none focus:ring-2 focus:ring-silk-500 focus:border-transparent"
              disabled={quickLoading}
              maxLength={5000}
            />
            <div className="flex items-center justify-between mt-1.5">
              <span className="text-[10px] text-ink-400">
                {quickJd.length < 10 ? "Min 10 chars" : `${quickJd.length}/5000`}
              </span>
              <button
                onClick={handleQuickAnalyze}
                disabled={uploadFiles.length === 0 || quickJd.trim().length < 10 || quickLoading}
                className="px-4 py-1.5 text-xs font-medium text-ink-50 bg-silk-600 rounded-lg hover:bg-silk-500 disabled:bg-ink-600 disabled:text-ink-400 disabled:cursor-not-allowed transition-colors"
              >
                {quickLoading ? "Analyzing&hellip;" : "Check Match"}
              </button>
            </div>
          </div>
        </div>

        {/* Quick result preview */}
        {quickResult && (
          <div className="mt-4 bg-ink-900 rounded-lg border border-ink-600 p-4 animate-slideUp">
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-sm font-semibold text-ink-50">Quick Result</h3>
              <span className="text-lg font-bold text-silk-400">
                {Math.round(quickResult.score * 100)}%
              </span>
            </div>
            <p className="text-xs text-ink-200 mb-2 [text-wrap:pretty]">{quickResult.explanation}</p>
            <div className="flex flex-wrap gap-1.5">
              {quickResult.matched_skills.slice(0, 6).map((s) => (
                <span key={s} className="text-[10px] bg-silk-500/20 text-silk-300 rounded-full px-2 py-0.5">
                  {s}
                </span>
              ))}
              {quickResult.gaps.slice(0, 4).map((s) => (
                <span key={s} className="text-[10px] bg-ink-700 text-ink-300 rounded-full px-2 py-0.5">
                  {s} &times;
                </span>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* Loading state */}
      {loading && <LoadingSkeleton />}

      {/* Error state */}
      {error && !loading && (
        <div className="mt-6">
          <ErrorMessage message={error} onDismiss={() => { setError(""); setErrorType(""); }} />
          {(errorType === "network" || errorType === "rate-limit" || errorType === "server") && (
            <div className="mt-3 flex justify-center">
              <button
                onClick={handleRetry}
                className="px-5 py-2 text-sm font-medium text-silk-300 bg-silk-500/10 border border-silk-500/30 rounded-lg hover:bg-silk-500/20 transition-colors"
              >
                Try again
              </button>
            </div>
          )}
        </div>
      )}

      {/* Empty results */}
      {!loading && hasSearched && !error && results.length === 0 && (
        <div className="mt-10 text-center py-12 px-4">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-ink-700 mb-4">
            <SearchIcon className="w-8 h-8 text-ink-300" />
          </div>
          <h3 className="text-lg font-semibold text-ink-100 mb-2">No matching candidates found</h3>
          <p className="text-base text-ink-200 max-w-md mx-auto mb-4 [text-wrap:pretty]">
            The search found no resumes that match your job description. Try broadening your search with more general terms or different keywords.
          </p>
          <button
            onClick={handleRetry}
            className="px-5 py-2 text-sm font-medium text-silk-300 bg-silk-500/10 border border-silk-500/30 rounded-lg hover:bg-silk-500/20 transition-colors"
          >
            Search again
          </button>
        </div>
      )}

      {/* Results */}
      {results.length > 0 && !loading && (
        <div className="mt-8">
          <ResultList results={results} jobDescription={lastQuery} latencyMs={latencyMs} />
          <div className="mt-6 flex items-center justify-center gap-4 flex-wrap">
            {hasMore && (
              <button
                onClick={handleShowMore}
                className="px-6 py-2.5 text-sm font-medium text-silk-300 bg-ink-800 border border-silk-500/30 rounded-lg hover:bg-ink-700 transition-colors"
              >
                Show more results ({totalAvailable - visibleCount} remaining)
              </button>
            )}
            <button
              onClick={handleReRank}
              disabled={reRanking}
              className="px-6 py-2.5 text-sm font-medium text-ink-50 bg-silk-600 rounded-lg hover:bg-silk-500 disabled:bg-ink-600 disabled:text-ink-400 disabled:cursor-not-allowed transition-colors"
            >
              {reRanking ? "Re-ranking&hellip;" : <span className="inline-flex items-center gap-1.5"><RefreshIcon /> Re-rank</span>}
            </button>
          </div>
          <p className="mt-2 text-center text-xs text-ink-300">
            Showing {results.length} of {totalAvailable} candidates
          </p>
        </div>
      )}

      {/* Initial empty state */}
      {!loading && !hasSearched && !error && results.length === 0 && <EmptyState />}
    </main>
  );
}
