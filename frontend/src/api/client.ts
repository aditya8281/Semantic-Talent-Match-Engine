// Requests are proxied through the Next.js server (/api/* → API_TARGET/*).
// This avoids CORS and keeps port wiring simple across all environments.
const API_BASE = "/api";

export interface HealthResponse {
  status: string;
  models_loaded: boolean;
  index_size: number;
  llm_available: boolean;
  circuit_breaker: Record<string, unknown> | null;
}

export interface RankResponse {
  results: CandidateResult[];
}
const REQUEST_TIMEOUT_MS = 30_000;

export interface CandidateResult {
  resume_id: string;
  category: string;
  score: number;
  rank: number;
  skills: string;
  education: string;
  experience: string;
  experience_years: number | null;
}

export interface SearchResponse {
  query_id: string;
  results: CandidateResult[];
  latency_ms: number;
}

export interface MetaJudgeInfo {
  archetype: string;
  archetype_description: string;
  confidence: number;
  base_score: number;
  suggestion: string;
}

export interface CandidatePersonaInfo {
  primary_role: string | null;
  secondary_roles: string[];
  experience_level: string | null;
  core_domains: string[];
  strengths: string[];
  career_focus: string[];
  confidence: number;
}

export interface JDIntentInfo {
  primary_intent: string;
  secondary_intents: string[];
  required_depth: string | null;
  key_actions: string[];
  role_type: string | null;
  confidence: number;
}

export interface SkillMaturityRecord {
  level: string;
  frequency: number;
  evidence: string[];
  section_types: string[];
  confidence: number;
}

export interface ProjectDimensionScores {
  difficulty: number;
  scale: number;
  originality: number;
  business_value: number;
  ai_usage: number;
  production_quality: number;
  impact: number;
}

export interface ProjectScore {
  heading: string;
  composite_score: number;
  dimensions: ProjectDimensionScores;
  detected_tech: string[];
  impact_evidence: string[];
}

export interface ProjectImportanceInfo {
  project_count: number;
  top_project: string | null;
  average_score: number;
  max_score: number;
  projects: ProjectScore[];
  top_techs: string[];
}

export interface ContradictionFlag {
  type: string;
  detail: string;
  confidence: number;
  skill: string;
}

export interface ContradictionsInfo {
  total: number;
  high_confidence: number;
  flags: ContradictionFlag[];
  breakdown: Record<string, number>;
}

export type SkillMaturityInfo = Record<string, SkillMaturityRecord>;

export interface CompletenessDimension {
  score: number;
  max: number;
  detail: string;
}

export interface CompletenessInfo {
  score: number;
  dimensions: Record<string, CompletenessDimension>;
  missing_sections: string[];
  contact_found: string[];
  strengths: string[];
  improvements: string[];
}

export interface JudgeBreakdownItem {
  key: string;
  label: string;
  score: number;
  weight: number;
  level: string;
  contribution: number;
  reason: string;
}

export interface ScoreBreakdown {
  composite: number;
  judge_breakdowns: JudgeBreakdownItem[];
  overall_assessment: string;
  key_drivers: string[];
  concerns: string[];
  explanation_parts: string[];
}

export interface AdaptiveScoringInfo {
  composite: number;
  weights: Record<string, number>;
  role_type: string | null;
  intent: string | null;
  contributions: Record<string, number>;
}

export interface EvidenceNode {
  id: string;
  type: string;
  label: string;
  source: string;
  confidence: number;
  evidence_text: string | null;
  children: EvidenceNode[];
  metadata: Record<string, unknown>;
}

export interface EvidenceGraphInfo {
  nodes: EvidenceNode[];
  entity_count: number;
  inference_count: number;
  root_nodes: string[];
}

export interface SelfEvalInfo {
  quality_score: number;
  warnings: string[];
  inconsistencies: string[];
  corrections: string[];
  confidence_adjustment: number;
}

export interface RecommendationItem {
  type: string;
  recommendation: string;
  skill: string;
  relevance: number;
  courses: { name: string; platform: string; url: string }[];
  reason: string;
}

export interface InferredCapability {
  capability: string;
  label: string;
  confidence: number;
  evidence: string[];
}

export interface ImplicitExpectation {
  skill: string;
  weight: number;
  source: string;
}

export interface JDProfileInfo {
  must_have_skills: string[];
  nice_to_have_skills: string[];
  experience_years: number | null;
  seniority: string | null;
  role_type: string | null;
  implicit_expectations: ImplicitExpectation[];
  detected_entities: string[];
  primary_intent: string | null;
  confidence: number;
}

export interface ConfidenceMetadata {
  persona: number | null;
  jd_intent: number | null;
  meta_judge: number | null;
  completeness: number | null;
  adaptive_composite: number | null;
}

export interface AnalyzeResponse {
  score: number;
  matched_skills: string[];
  related_skills: string[] | null;
  gaps: string[];
  suggestions: string[];
  explanation: string;
  skill_breakdown: string[];
  meta_judge?: MetaJudgeInfo;
  candidate_persona?: CandidatePersonaInfo;
  jd_intent?: JDIntentInfo;
  skill_maturity?: SkillMaturityInfo;
  project_importance?: ProjectImportanceInfo;
  contradictions?: ContradictionsInfo;
  completeness?: CompletenessInfo;
  score_breakdown?: ScoreBreakdown;
  adaptive_scoring?: AdaptiveScoringInfo;
  evidence_graph?: EvidenceGraphInfo;
  evaluation?: SelfEvalInfo;
  recommendations?: RecommendationItem[];
  inferred_capabilities?: InferredCapability[];
  jd_profile?: JDProfileInfo;
  confidence?: ConfidenceMetadata;
  judge_scores: {
    semantic: number;
    skills: number;
    experience: number;
    education: number;
    projects: number;
  };
  experience_years: number | null;
  education_level: string | null;
  has_degree: boolean | null;
}

export interface ExplainResponse {
  explanation: string;
  key_strengths: string[];
  key_gaps: string[];
}

export class ApiError extends Error {
  status: number;
  isRateLimit: boolean;
  isServerError: boolean;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.isRateLimit = status === 429;
    this.isServerError = status >= 500;
  }
}

async function fetchWithTimeout(
  input: RequestInfo,
  init?: RequestInit,
  timeoutMs = REQUEST_TIMEOUT_MS,
): Promise<Response> {
  const timeoutController = new AbortController();
  const timer = setTimeout(() => timeoutController.abort(), timeoutMs);
  try {
    // Combine caller's signal + timeout signal so both can abort
    const signals: AbortSignal[] = [timeoutController.signal];
    if (init?.signal) signals.push(init.signal);
    const combined = signals.length > 1 ? AbortSignal.any(signals) : signals[0];
    const res = await fetch(input, { ...init, signal: combined });
    return res;
  } finally {
    clearTimeout(timer);
  }
}

async function parseJsonSafe(res: Response): Promise<unknown> {
  const text = await res.text();
  try {
    return JSON.parse(text);
  } catch {
    throw new ApiError(
      `Invalid JSON response (status ${res.status})`,
      res.status,
    );
  }
}

export async function searchResumes(
  jd: string,
  topK = 30,
  signal?: AbortSignal,
): Promise<SearchResponse> {
  const res = await fetchWithTimeout(
    `${API_BASE}/search`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ job_description: jd, top_k: Math.min(topK, 50) }),
      signal,
    },
  );
  if (!res.ok) {
    const err = (await parseJsonSafe(res)) as { detail?: string };
    const msg =
      res.status === 429
        ? "Rate limit reached. Please wait a moment before trying again."
        : res.status === 503
          ? "Server is busy or loading. Please try again."
          : err.detail || `Search failed (${res.status})`;
    throw new ApiError(msg, res.status);
  }
  return (await parseJsonSafe(res)) as SearchResponse;
}

export async function fetchHealth(signal?: AbortSignal): Promise<HealthResponse> {
  const res = await fetchWithTimeout(`${API_BASE}/health`, { signal });
  if (!res.ok) throw new ApiError(`Health check failed (${res.status})`, res.status);
  return (await parseJsonSafe(res)) as HealthResponse;
}

export async function rankResumes(
  jd: string,
  resumeIds: string[],
  topK = 10,
  signal?: AbortSignal,
): Promise<RankResponse> {
  const res = await fetchWithTimeout(
    `${API_BASE}/rank`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ job_description: jd, resume_ids: resumeIds, top_k: Math.min(topK, 50) }),
      signal,
    },
  );
  if (!res.ok) {
    const err = (await parseJsonSafe(res)) as { detail?: string };
    throw new ApiError(err.detail || `Ranking failed (${res.status})`, res.status);
  }
  return (await parseJsonSafe(res)) as RankResponse;
}

export async function explainMatch(
  jd: string,
  resumeId: string,
  score: number,
  signal?: AbortSignal,
): Promise<ExplainResponse> {
  const res = await fetchWithTimeout(
    `${API_BASE}/explain`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        job_description: jd,
        resume_id: resumeId,
        score,
      }),
      signal,
    },
  );
  if (!res.ok) {
    const err = (await parseJsonSafe(res)) as { detail?: string };
    const msg =
      res.status === 429
        ? "Rate limit reached. Please wait a moment."
        : err.detail || `Explanation failed (${res.status})`;
    throw new ApiError(msg, res.status);
  }
  return (await parseJsonSafe(res)) as ExplainResponse;
}

export async function analyzeResume(
  resumeFile: File,
  jobDescription: string,
  signal?: AbortSignal,
): Promise<AnalyzeResponse> {
  const formData = new FormData();
  formData.append("resume", resumeFile);
  formData.append("job_description", jobDescription);

  const res = await fetchWithTimeout(
    `${API_BASE}/analyze`,
    {
      method: "POST",
      body: formData,
      signal,
    },
    60_000,
  );
  if (!res.ok) {
    const err = (await parseJsonSafe(res)) as { detail?: string };
    throw new ApiError(err.detail || "Analysis failed", res.status);
  }
  return (await parseJsonSafe(res)) as AnalyzeResponse;
}

export interface BatchResultItem {
  filename: string;
  rank: number;
  score: number;
  matched_skills: string[];
  related_skills: string[] | null;
  gaps: string[];
  suggestions: string[];
  explanation: string;
  skill_breakdown: string[];
  meta_judge?: MetaJudgeInfo;
  candidate_persona?: CandidatePersonaInfo;
  jd_intent?: JDIntentInfo;
  skill_maturity?: SkillMaturityInfo;
  project_importance?: ProjectImportanceInfo;
  contradictions?: ContradictionsInfo;
  completeness?: CompletenessInfo;
  score_breakdown?: ScoreBreakdown;
  adaptive_scoring?: AdaptiveScoringInfo;
  evidence_graph?: EvidenceGraphInfo;
  evaluation?: SelfEvalInfo;
  recommendations?: RecommendationItem[];
  inferred_capabilities?: InferredCapability[];
  jd_profile?: JDProfileInfo;
  confidence?: ConfidenceMetadata;
  judge_scores?: {
    semantic: number;
    skills: number;
    experience: number;
    education: number;
    projects: number;
  };
  experience_years: number | null;
  education_level: string | null;
  has_degree: boolean | null;
}

export interface BatchResponse {
  results: BatchResultItem[];
  errors: { filename: string; error: string }[];
  total: number;
  failed: number;
}

export async function analyzeBatch(
  resumeFiles: File[],
  jobDescription: string,
  signal?: AbortSignal,
): Promise<BatchResponse> {
  const formData = new FormData();
  for (const f of resumeFiles) {
    formData.append("resumes", f);
  }
  formData.append("job_description", jobDescription);

  const res = await fetchWithTimeout(
    `${API_BASE}/analyze/batch`,
    {
      method: "POST",
      body: formData,
      signal,
    },
    120_000,
  );
  if (!res.ok) {
    const err = (await parseJsonSafe(res)) as { detail?: string };
    throw new ApiError(err.detail || "Batch analysis failed", res.status);
  }
  return (await parseJsonSafe(res)) as BatchResponse;
}

// ── Settings & LLM Management ─────────────────────────────────────────────

export interface SettingsResponse {
  use_local_llm: boolean;
  llm_backend: string;
  llm_model: string;
  ollama_model: string;
  top_k_retrieve: number;
  top_k_rerank: number;
  bm25_k1: number;
  bm25_b: number;
  bm25_delta: number;
  ce_batch_size: number;
  embedding_model: string;
  cross_encoder_model: string;
  faiss_index_type: string;
  faiss_index_path: string;
  host: string;
  port: number;
  log_level: string;
  random_seed: number;
  cors_origins: string;
  ce_timeout_ms: number;
  db_pool_max: number;
}

export interface OllamaModelInfo {
  name: string;
  size: string;
  modified: string;
}

export interface LlmStatusResponse {
  ollama_available: boolean;
  installed_models: OllamaModelInfo[];
  current_backend: string;
  current_model: string;
  ollama_model: string;
  use_local_llm: boolean;
}

export async function fetchSettings(signal?: AbortSignal): Promise<SettingsResponse> {
  const res = await fetchWithTimeout(`${API_BASE}/settings`, { signal });
  if (!res.ok) throw new ApiError(`Failed to fetch settings (${res.status})`, res.status);
  return (await parseJsonSafe(res)) as SettingsResponse;
}

export async function updateSettings(
  updates: Partial<{
    use_local_llm: boolean;
    llm_backend: string;
    llm_model: string;
    ollama_model: string;
    top_k_retrieve: number;
    top_k_rerank: number;
  }>,
  signal?: AbortSignal,
): Promise<SettingsResponse> {
  const res = await fetchWithTimeout(
    `${API_BASE}/settings`,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(updates),
      signal,
    },
  );
  if (!res.ok) {
    const err = (await parseJsonSafe(res)) as { detail?: string };
    throw new ApiError(err.detail || "Failed to update settings", res.status);
  }
  return (await parseJsonSafe(res)) as SettingsResponse;
}

export async function fetchLlmStatus(signal?: AbortSignal): Promise<LlmStatusResponse> {
  const res = await fetchWithTimeout(`${API_BASE}/settings/llm`, { signal });
  if (!res.ok) throw new ApiError(`Failed to fetch LLM status (${res.status})`, res.status);
  return (await parseJsonSafe(res)) as LlmStatusResponse;
}

export async function pullOllamaModel(
  name: string,
  signal?: AbortSignal,
): Promise<{ ok: boolean; model: string; error?: string }> {
  const res = await fetchWithTimeout(
    `${API_BASE}/settings/llm/pull`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name }),
      signal,
    },
    120_000,
  );
  if (!res.ok) {
    const err = (await parseJsonSafe(res)) as { detail?: string };
    throw new ApiError(err.detail || "Pull failed", res.status);
  }
  return (await parseJsonSafe(res)) as { ok: boolean; model: string };
}

export async function activateLlmModel(
  backend: string,
  model: string,
  signal?: AbortSignal,
): Promise<{ ok: boolean; backend: string; model: string }> {
  const res = await fetchWithTimeout(
    `${API_BASE}/settings/llm/use`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ backend, model }),
      signal,
    },
  );
  if (!res.ok) {
    const err = (await parseJsonSafe(res)) as { detail?: string };
    throw new ApiError(err.detail || "Failed to activate model", res.status);
  }
  return (await parseJsonSafe(res)) as { ok: boolean; backend: string; model: string };
}
