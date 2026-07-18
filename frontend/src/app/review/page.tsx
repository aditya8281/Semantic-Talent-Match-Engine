"use client";

import { useState, useCallback, useRef } from "react";
import ResumeUpload from "@/components/ResumeUpload";
import ReviewResult from "@/components/ReviewResult";
import BatchResultList from "@/components/BatchResultList";
import { DocumentIcon } from "@/components/Icons";
import ErrorMessage from "@/components/ErrorMessage";
import {
  analyzeBatch,
  analyzeResume,
  type BatchResponse,
  type AnalyzeResponse,
} from "@/api/client";

export default function ReviewPage() {
  const [mode, setMode] = useState<"single" | "batch">("batch");
  const [files, setFiles] = useState<File[]>([]);
  const [jdText, setJdText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [batchResult, setBatchResult] = useState<BatchResponse | null>(null);
  const [singleResult, setSingleResult] = useState<AnalyzeResponse | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const uploadingRef = useRef(false);

  const handleFiles = useCallback((incoming: File[]) => {
    setFiles((prev) => {
      const existing = new Set(prev.map((f) => f.name));
      const deduped = incoming.filter((f) => !existing.has(f.name));
      return [...prev, ...deduped];
    });
    setBatchResult(null);
    setSingleResult(null);
  }, []);

  const clearMode = useCallback(() => {
    setBatchResult(null);
    setSingleResult(null);
    setError("");
  }, []);

  const switchMode = useCallback((m: "single" | "batch") => {
    setMode(m);
    setFiles([]);
    clearMode();
  }, [clearMode]);

  const handleAnalyze = useCallback(async () => {
    if (files.length === 0 || jdText.trim().length < 10 || loading || uploadingRef.current) return;

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    uploadingRef.current = true;

    setLoading(true);
    clearMode();

    try {
      if (mode === "single" && files.length >= 1) {
        const res = await analyzeResume(files[0]!, jdText.trim(), controller.signal);
        if (controller.signal.aborted) return;
        setSingleResult(res);
      } else {
        const res = await analyzeBatch(files, jdText.trim(), controller.signal);
        if (controller.signal.aborted) return;
        setBatchResult(res);
      }
    } catch (e: unknown) {
      if (e instanceof DOMException && e.name === "AbortError") return;
      setError(e instanceof Error ? e.message : "Analysis failed");
    } finally {
      setLoading(false);
      uploadingRef.current = false;
    }
  }, [files, jdText, mode, loading, clearMode]);

  const canAnalyze = files.length > 0 && jdText.trim().length >= 10;
  const showResult = batchResult || singleResult;

  return (
    <main className="max-w-4xl mx-auto px-4 py-8">
      {/* Header */}
      <header className="mb-8">
        <h1 className="text-2xl font-bold text-ink-50 text-balance">Resume Analysis</h1>
        <p className="text-base text-ink-200 mt-1 [text-wrap:pretty]">
          Upload resumes (PDF) and a job description. Get ranked compatibility scores,
          skill gap analysis, and improvement suggestions.
        </p>
      </header>

      {/* Mode toggle */}
      <div className="flex gap-1 bg-ink-700 rounded-lg p-1 w-fit mb-4" role="tablist" aria-label="Analysis mode">
        <button
          role="tab"
          aria-selected={mode === "single"}
          onClick={() => switchMode("single")}
          className={`px-4 py-2 text-sm font-medium rounded-md transition-all ${
            mode === "single"
              ? "bg-ink-800 text-silk-300 shadow-sm"
              : "text-ink-200 hover:text-ink-50"
          }`}
        >
          Single Resume
        </button>
        <button
          role="tab"
          aria-selected={mode === "batch"}
          onClick={() => switchMode("batch")}
          className={`px-4 py-2 text-sm font-medium rounded-md transition-all ${
            mode === "batch"
              ? "bg-ink-800 text-silk-300 shadow-sm"
              : "text-ink-200 hover:text-ink-50"
          }`}
        >
          Batch ({files.length})
        </button>
      </div>

      {/* Input grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <ResumeUpload
          files={files}
          onFiles={handleFiles}
          disabled={loading}
        />

        <div>
          <label htmlFor="review-jd" className="block text-sm font-medium text-ink-200 mb-1">
            Job Description
          </label>
          <textarea
            id="review-jd"
            value={jdText}
            onChange={(e) => setJdText(e.target.value)}
            placeholder="Paste the job description here..."
            className="w-full h-32 p-3 bg-ink-900 border border-ink-600 rounded-lg resize-y focus:outline-none focus:ring-2 focus:ring-silk-500 focus:border-transparent text-sm text-ink-50 placeholder-ink-400"
            disabled={loading}
            maxLength={5000}
          />
          <div className="flex items-center justify-between mt-2">
            <span className="text-xs text-ink-400">
              {jdText.length < 10 ? "Min 10 characters" : `${jdText.length} / 5000`}
            </span>
          </div>
        </div>
      </div>

      {/* Analyze button */}
      <div className="mt-6 flex items-center justify-center gap-3">
        <button
          onClick={handleAnalyze}
          disabled={!canAnalyze || loading}
          className="px-8 py-2.5 bg-silk-600 text-ink-50 rounded-lg font-medium text-sm disabled:bg-ink-600 disabled:text-ink-400 disabled:cursor-not-allowed hover:bg-silk-500 transition-colors"
        >
          {loading
            ? mode === "single"
              ? "Analyzing…"
              : `Analyzing ${files.length} file${files.length > 1 ? "s" : ""}…`
            : mode === "single"
              ? "Analyze Resume"
              : `Analyze ${files.length} file${files.length > 1 ? "s" : ""}`}
        </button>
      </div>

      {/* Loading state */}
      {loading && (
        <div className="mt-8" role="status" aria-live="polite">
          <div className="flex items-center justify-center py-12">
            <div className="animate-spin h-8 w-8 border-4 border-silk-500 border-t-transparent rounded-full" />
            <span className="ml-3 text-sm text-ink-200">
              Processing resume{mode === "batch" && files.length > 1 ? "s" : ""}…
            </span>
          </div>
          {/* Skeleton */}
          <div className="space-y-3">
            <div className="h-4 bg-ink-700 rounded w-3/4 animate-pulse" />
            <div className="h-4 bg-ink-700 rounded w-1/2 animate-pulse" />
            <div className="h-4 bg-ink-700 rounded w-2/3 animate-pulse" />
          </div>
        </div>
      )}

      {/* Error state */}
      {error && !showResult && <div className="mt-4"><ErrorMessage message={error} onDismiss={() => setError("")} /></div>}

      {/* Single result */}
      {singleResult && !loading && (
        <ReviewResult
          score={singleResult.score}
          matchedSkills={singleResult.matched_skills}
          relatedSkills={singleResult.related_skills ?? null}
          gaps={singleResult.gaps}
          suggestions={singleResult.suggestions}
          explanation={singleResult.explanation}
          experienceYears={singleResult.experience_years ?? null}
          educationLevel={singleResult.education_level ?? null}
          judgeScores={singleResult.judge_scores}
          skillBreakdown={singleResult.skill_breakdown}
          metaJudge={singleResult.meta_judge}
          candidatePersona={singleResult.candidate_persona}
          jdIntent={singleResult.jd_intent}
          skillMaturity={singleResult.skill_maturity}
          projectImportance={singleResult.project_importance}
          contradictions={singleResult.contradictions}
          completeness={singleResult.completeness}
          scoreBreakdown={singleResult.score_breakdown}
          confidence={singleResult.confidence}
          adaptiveScoring={singleResult.adaptive_scoring}
          evaluation={singleResult.evaluation}
          recommendations={singleResult.recommendations}
          evidenceGraph={singleResult.evidence_graph}
          inferredCapabilities={singleResult.inferred_capabilities}
          jdProfile={singleResult.jd_profile}
        />
      )}

      {/* Batch result */}
      {batchResult && !loading && (
        <>
          {batchResult.total === 1 ? (
            (() => {
              const r = batchResult.results[0];
              if (!r) return null;
              return (
                <ReviewResult
                  score={r.score}
                  matchedSkills={r.matched_skills}
                  relatedSkills={r.related_skills ?? null}
                  gaps={r.gaps}
                  suggestions={r.suggestions}
                  explanation={r.explanation}
                  experienceYears={r.experience_years ?? null}
                  educationLevel={r.education_level ?? null}
                  judgeScores={r.judge_scores}
                  skillBreakdown={r.skill_breakdown}
                  metaJudge={r.meta_judge}
                  candidatePersona={r.candidate_persona}
                  jdIntent={r.jd_intent}
                  skillMaturity={r.skill_maturity}
                  projectImportance={r.project_importance}
                  contradictions={r.contradictions}
                  completeness={r.completeness}
                  scoreBreakdown={r.score_breakdown}
                  confidence={r.confidence}
                  adaptiveScoring={r.adaptive_scoring}
                  evaluation={r.evaluation}
                  recommendations={r.recommendations}
                  evidenceGraph={r.evidence_graph}
                  inferredCapabilities={r.inferred_capabilities}
                  jdProfile={r.jd_profile}
                />
              );
            })()
          ) : (
            <BatchResultList results={batchResult.results} errors={batchResult.errors} />
          )}

          {/* All failed */}
          {batchResult.total === 0 && batchResult.failed > 0 && (
            <div className="mt-8 p-4 bg-red-900/30 border border-red-700/50 rounded-lg">
              <p className="text-sm font-semibold text-red-300">
                All {batchResult.failed} file{batchResult.failed > 1 ? "s" : ""} failed
              </p>
              <ul className="mt-1 space-y-0.5">
                {batchResult.errors.map((e, i) => (
                  <li key={i} className="text-xs text-red-400">{e.filename}: {e.error}</li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}

      {/* Empty state */}
      {!loading && !showResult && !error && files.length === 0 && (
        <div className="mt-10 text-center py-12 px-4">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-ink-700 mb-4">
            <DocumentIcon className="w-8 h-8 text-ink-300" />
          </div>
          <h3 className="text-lg font-semibold text-ink-100 mb-2">
            {mode === "single" ? "Analyze one resume" : "Ready to analyze"}
          </h3>
          <p className="text-base text-ink-200 max-w-md mx-auto [text-wrap:pretty]">
            Upload one or more PDF resumes, paste a job description, and click analyze
            to get compatibility scores and detailed skill gap analysis.
          </p>
        </div>
      )}
    </main>
  );
}
