const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const REQUEST_TIMEOUT_MS = 15_000;

export interface CandidateResult {
  resume_id: string;
  category: string;
  score: number;
  rank: number;
  skills: string;
  education: string;
  experience: string;
}

export interface SearchResponse {
  query_id: string;
  results: CandidateResult[];
  latency_ms: number;
}

export interface ExplainResponse {
  explanation: string;
  key_strengths: string[];
  key_gaps: string[];
}

class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function fetchWithTimeout(
  input: RequestInfo,
  init?: RequestInit,
  timeoutMs = REQUEST_TIMEOUT_MS,
): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(input, { ...init, signal: controller.signal });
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
  topK = 10,
  signal?: AbortSignal,
): Promise<SearchResponse> {
  const res = await fetchWithTimeout(
    `${API_BASE}/search`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ job_description: jd, top_k: topK }),
      signal,
    },
  );
  if (!res.ok) {
    const err = (await parseJsonSafe(res)) as { detail?: string };
    throw new ApiError(err.detail || "Search failed", res.status);
  }
  return (await parseJsonSafe(res)) as SearchResponse;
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
    throw new ApiError(err.detail || "Explanation failed", res.status);
  }
  return (await parseJsonSafe(res)) as ExplainResponse;
}
