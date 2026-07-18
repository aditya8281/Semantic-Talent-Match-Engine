import CompatibilityGauge from "./CompatibilityGauge";
import SkillMatchPanel from "./SkillMatchPanel";
import SuggestionList from "./SuggestionList";
import ArchetypeBadge from "./ArchetypeBadge";
import { ClockIcon, GraduationIcon, StarIcon, CheckIcon, ArrowRightIcon } from "./Icons";
import { useState, type ReactNode } from "react";
import EvidenceGraph from "./EvidenceGraph";
import ExportButton from "./ExportButton";
import type {
  MetaJudgeInfo, CandidatePersonaInfo, JDIntentInfo,
  SkillMaturityInfo, ProjectImportanceInfo, ContradictionsInfo,
  CompletenessInfo, ScoreBreakdown, ConfidenceMetadata, AdaptiveScoringInfo,
  SelfEvalInfo, RecommendationItem, EvidenceGraphInfo,
  InferredCapability, JDProfileInfo,
} from "@/api/client";

interface JudgeScores {
  semantic: number;
  skills: number;
  experience: number;
  education: number;
  projects: number;
}

interface ReviewResultProps {
  score: number;
  matchedSkills: string[];
  relatedSkills: string[] | null;
  gaps: string[];
  suggestions: string[];
  explanation: string;
  experienceYears: number | null;
  educationLevel: string | null;
  judgeScores?: JudgeScores;
  skillBreakdown?: string[];
  metaJudge?: MetaJudgeInfo;
  candidatePersona?: CandidatePersonaInfo;
  jdIntent?: JDIntentInfo;
  skillMaturity?: SkillMaturityInfo;
  projectImportance?: ProjectImportanceInfo;
  contradictions?: ContradictionsInfo;
  completeness?: CompletenessInfo;
  scoreBreakdown?: ScoreBreakdown;
  confidence?: ConfidenceMetadata;
  adaptiveScoring?: AdaptiveScoringInfo;
  evaluation?: SelfEvalInfo;
  recommendations?: RecommendationItem[];
  evidenceGraph?: EvidenceGraphInfo;
  inferredCapabilities?: InferredCapability[];
  jdProfile?: JDProfileInfo;
}

function InfoChip({ icon, label }: { icon: ReactNode; label: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 text-xs font-medium text-ink-200 bg-ink-700 rounded-full px-3 py-1">
      <span className="text-ink-300" aria-hidden="true">{icon}</span>
      {label}
    </span>
  );
}

const INTENT_LABELS: Record<string, string> = {
  build: "Building",
  improve: "Improving",
  deploy: "Deploying",
  research: "Researching",
  maintain: "Maintaining",
  evaluate: "Evaluating",
};

export default function ReviewResult({
  score,
  matchedSkills,
  relatedSkills,
  gaps,
  suggestions,
  explanation,
  experienceYears,
  educationLevel,
  judgeScores,
  skillBreakdown,
  metaJudge,
  candidatePersona,
  jdIntent,
  skillMaturity,
  projectImportance,
  contradictions,
  completeness,
  scoreBreakdown,
  confidence,
  adaptiveScoring,
  evaluation,
  recommendations,
  evidenceGraph,
  inferredCapabilities,
  jdProfile,
}: ReviewResultProps) {
  const [view, setView] = useState<"recruiter" | "candidate">("recruiter");
  const judgeLabels: [keyof JudgeScores, string][] = [
    ["semantic", "Semantic"],
    ["skills", "Skills"],
    ["experience", "Experience"],
    ["education", "Education"],
    ["projects", "Projects"],
  ];
  return (
    <div className="mt-8 animate-fadeIn">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-lg font-semibold text-ink-50">Analysis Results</h2>

        <div className="flex items-center gap-2">
          <ExportButton
            data={{
              score,
              explanation,
              matched_skills: matchedSkills,
              gaps,
              meta_judge: metaJudge,
              candidate_persona: candidatePersona,
              jd_intent: jdIntent,
              suggestions,
            }}
            filename={`analysis-${Date.now()}.json`}
          />
          {/* View toggle */}
        <div className="flex bg-ink-700 rounded-lg p-0.5 text-xs font-medium" role="tablist">
          <button
            role="tab"
            aria-selected={view === "recruiter"}
            onClick={() => setView("recruiter")}
            className={`px-3 py-1.5 rounded-md transition-all ${
              view === "recruiter" ? "bg-ink-800 text-silk-300 shadow-sm" : "text-ink-200 hover:text-ink-50"
            }`}
          >
            Recruiter View
          </button>
          <button
            role="tab"
            aria-selected={view === "candidate"}
            onClick={() => setView("candidate")}
            className={`px-3 py-1.5 rounded-md transition-all ${
              view === "candidate" ? "bg-ink-800 text-silk-300 shadow-sm" : "text-ink-200 hover:text-ink-50"
            }`}
          >
            Candidate View
          </button>
        </div>
      </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Score gauge + archetype */}
        <div className="bg-ink-800 rounded-xl border border-ink-600 shadow-sm p-6 flex flex-col items-center justify-center gap-3">
          <CompatibilityGauge score={score} />
          {metaJudge && (
            <ArchetypeBadge archetype={metaJudge.archetype} confidence={metaJudge.confidence} />
          )}
        </div>

        {/* Explanation + metadata */}
        <div className="md:col-span-2 bg-ink-800 rounded-xl border border-ink-600 shadow-sm p-5 space-y-4">
          {view === "recruiter" && (
            <>
              <p className="text-sm text-ink-200 leading-relaxed">{explanation}</p>

              {/* Metadata chips */}
              {(experienceYears !== null || educationLevel) && (
                <div className="flex flex-wrap gap-2">
                  {experienceYears !== null && (
                    <InfoChip icon={<ClockIcon className="w-3.5 h-3.5" />} label={`${experienceYears} years experience`} />
                  )}
                  {educationLevel && (
                    <InfoChip icon={<GraduationIcon className="w-3.5 h-3.5" />} label={educationLevel.charAt(0).toUpperCase() + educationLevel.slice(1)} />
                  )}
                </div>
              )}

              {/* Candidate Persona */}
              {candidatePersona && candidatePersona.primary_role && (
                <div className="bg-silk-500/10 rounded-lg p-3 border border-silk-500/30">
                  <div className="flex items-center gap-2 mb-1.5">
                    <StarIcon className="w-3.5 h-3.5 text-silk-400" />
                    <span className="text-xs font-semibold text-silk-300">Candidate Persona</span>
                    <span className="text-[10px] text-silk-400 ml-auto">
                      {Math.round(candidatePersona.confidence * 100)}% confidence
                    </span>
                  </div>
                  <p className="text-sm font-semibold text-ink-50">
                    {candidatePersona.primary_role}
                    {candidatePersona.secondary_roles.length > 0 && (
                      <span className="font-normal text-ink-200">
                        {" · "}{candidatePersona.secondary_roles.join(", ")}
                      </span>
                    )}
                  </p>
                  {candidatePersona.strengths.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 mt-1.5">
                      {candidatePersona.strengths.map((s) => (
                        <span key={s} className="text-[10px] font-medium text-silk-300 bg-silk-500/20 rounded-full px-2 py-0.5">
                          {s}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* JD Intent */}
              {jdIntent && jdIntent.primary_intent && (
                <div className="bg-indigo-900/30 rounded-lg p-3 border border-indigo-700/40">
                  <div className="flex items-center gap-2 mb-1.5">
                    <ArrowRightIcon className="w-3.5 h-3.5 text-indigo-400" />
                    <span className="text-xs font-semibold text-indigo-300">Role Intent</span>
                    <span className="text-[10px] text-indigo-400 ml-auto">
                      {Math.round(jdIntent.confidence * 100)}% confidence
                    </span>
                  </div>
                  <p className="text-sm font-semibold text-ink-50">
                    {INTENT_LABELS[jdIntent.primary_intent] ?? jdIntent.primary_intent}
                    {jdIntent.required_depth && (
                      <span className="font-normal text-ink-200">
                        {" · "}{jdIntent.required_depth.replace("_", " ")} depth
                      </span>
                    )}
                  </p>
                  {jdIntent.key_actions.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 mt-1.5">
                      {jdIntent.key_actions.slice(0, 4).map((a) => (
                        <span key={a} className="text-[10px] font-medium text-indigo-300 bg-indigo-900/30 rounded-full px-2 py-0.5">
                          {a}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* JD Profile — Implicit Expectations */}
              {jdProfile && jdProfile.implicit_expectations && jdProfile.implicit_expectations.length > 0 && (
                <div className="bg-teal-900/30 rounded-lg p-3 border border-teal-700/40">
                  <div className="flex items-center gap-2 mb-1.5">
                    <span className="text-teal-300 text-xs font-semibold">Implicit Expectations</span>
                    <span className="text-[10px] text-teal-400 ml-auto">
                      {jdProfile.must_have_skills?.length ?? 0} must-have · {jdProfile.nice_to_have_skills?.length ?? 0} nice-to-have
                    </span>
                  </div>
                  <p className="text-[11px] text-teal-200 mb-2">
                    Skills the JD implies even though it doesn't say so explicitly
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {jdProfile.implicit_expectations.slice(0, 6).map((exp, i) => (
                      <span key={i} className="text-[10px] font-medium text-teal-300 bg-teal-900/30 rounded-full px-2 py-0.5">
                        {exp.skill.replace(/_/g, " ")} · {Math.round(exp.weight * 100)}%
                      </span>
                    ))}
                  </div>
                  {jdProfile.seniority && (
                    <p className="text-[10px] text-teal-400 mt-1.5">
                      Seniority: {jdProfile.seniority}
                      {jdProfile.experience_years ? ` · ${jdProfile.experience_years}+ yrs` : ""}
                    </p>
                  )}
                </div>
              )}

              {/* Confidence metadata */}
              {confidence && (
                <div>
                  <h4 className="text-xs font-semibold text-ink-100 mb-2">Confidence</h4>
                  <div className="flex flex-wrap gap-2">
                    {confidence.persona !== null && (
                      <span className="text-[10px] bg-ink-700 text-ink-200 rounded-full px-2 py-0.5">
                        Persona: {Math.round(confidence.persona * 100)}%
                      </span>
                    )}
                    {confidence.jd_intent !== null && (
                      <span className="text-[10px] bg-ink-700 text-ink-200 rounded-full px-2 py-0.5">
                        Intent: {Math.round(confidence.jd_intent * 100)}%
                      </span>
                    )}
                    {confidence.meta_judge !== null && (
                      <span className="text-[10px] bg-ink-700 text-ink-200 rounded-full px-2 py-0.5">
                        Meta: {Math.round(confidence.meta_judge * 100)}%
                      </span>
                    )}
                    {confidence.completeness !== null && (
                      <span className="text-[10px] bg-ink-700 text-ink-200 rounded-full px-2 py-0.5">
                        Completeness: {Math.round(confidence.completeness * 100)}%
                      </span>
                    )}
                  </div>
                </div>
              )}

              {/* Adaptive weights */}
              {adaptiveScoring && (
                <details className="group">
                  <summary className="text-xs font-semibold text-ink-300 cursor-pointer hover:text-ink-100 select-none">
                    Scoring weights · {adaptiveScoring.role_type ?? "default"} · {adaptiveScoring.intent ?? "general"}
                  </summary>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {Object.entries(adaptiveScoring.weights).map(([key, w]) => (
                      <span key={key} className="text-[10px] bg-ink-700 text-ink-200 rounded px-1.5 py-0.5 border border-ink-600">
                        {key}: {Math.round(w * 100)}%
                      </span>
                    ))}
                  </div>
                </details>
              )}

              {/* Self-evaluation */}
              {evaluation && evaluation.warnings.length + evaluation.inconsistencies.length > 0 && (
                <div className="bg-red-900/30 rounded-lg p-3 border border-red-700/50">
                  <div className="flex items-center gap-2 mb-1.5">
                    <span className="text-red-300 text-xs font-semibold">Analysis Quality</span>
                    <span className="text-[10px] text-red-400 ml-auto">{Math.round(evaluation.quality_score * 100)}%</span>
                  </div>
                  {evaluation.warnings.map((w, i) => (
                    <p key={i} className="text-[11px] text-red-300 flex gap-1.5 mb-1">
                      <span>⚠</span><span>{w}</span>
                    </p>
                  ))}
                  {evaluation.inconsistencies.map((inc, i) => (
                    <p key={i} className="text-[11px] text-amber-300 flex gap-1.5 mb-1">
                      <span>!</span><span>{inc}</span>
                    </p>
                  ))}
                </div>
              )}

              {/* Contradictions */}
              {contradictions && contradictions.total > 0 && (
                <div className="bg-amber-900/30 rounded-lg p-3 border border-amber-700/40">
                  <div className="flex items-center gap-2 mb-1.5">
                    <span className="text-amber-300 text-xs font-semibold">⚠ Contradictions</span>
                    <span className="text-[10px] text-amber-400 ml-auto">{contradictions.total} found · {contradictions.high_confidence} high confidence</span>
                  </div>
                  <ul className="space-y-1">
                    {contradictions.flags.slice(0, 4).map((f, i) => (
                      <li key={i} className="text-[11px] text-amber-200 flex gap-1.5">
                        <span className="opacity-60 mt-0.5">•</span>
                        <span>{f.detail}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Judge scores + Score breakdown */}
              {judgeScores && (
                <div>
                  <h4 className="text-xs font-semibold text-ink-100 mb-2">Judge Scores</h4>
                  <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
                    {judgeLabels.map(([key, label]) => {
                      const v = judgeScores[key];
                      return (
                        <div key={key} className="flex flex-col items-center gap-0.5">
                          <span className="text-xs text-ink-300">{label}</span>
                          <div className="w-full bg-ink-600 rounded-full h-2 overflow-hidden">
                            <div
                              className="h-full rounded-full bg-silk-400 transition-all"
                              style={{ width: `${Math.round(v * 100)}%` }}
                            />
                          </div>
                          <span className="text-[11px] font-medium text-ink-100">{Math.round(v * 100)}%</span>
                        </div>
                      );
                    })}
                  </div>
                  {scoreBreakdown && (
                    <details className="group mt-2">
                      <summary className="text-xs font-medium text-ink-300 cursor-pointer hover:text-ink-100 select-none">
                        Score drivers &amp; concerns
                      </summary>
                      <div className="mt-2 space-y-1.5 text-xs text-ink-200">
                        {scoreBreakdown.key_drivers.map((d, i) => (
                          <p key={i} className="flex gap-1.5"><span className="text-emerald-400">▲</span>{d}</p>
                        ))}
                        {scoreBreakdown.concerns.map((c, i) => (
                          <p key={i} className="flex gap-1.5"><span className="text-amber-400">▼</span>{c}</p>
                        ))}
                      </div>
                    </details>
                  )}
                </div>
              )}

              <SkillMatchPanel
                matched={matchedSkills}
                related={relatedSkills}
                gaps={gaps}
              />

              {/* Skill breakdown */}
              {skillBreakdown && skillBreakdown.length > 0 && (
                <details className="group">
                  <summary className="text-xs font-semibold text-ink-300 cursor-pointer hover:text-ink-100 select-none">
                    Skill Evidence ({skillBreakdown.length})
                  </summary>
                  <ul className="mt-2 space-y-1">
                    {skillBreakdown.map((ev, i) => (
                      <li key={i} className="text-xs text-ink-300 leading-relaxed pl-2 border-l-2 border-ink-600">{ev}</li>
                    ))}
                  </ul>
                </details>
              )}

              {/* Inferred Capabilities */}
              {inferredCapabilities && inferredCapabilities.length > 0 && (
                <div>
                  <h4 className="text-xs font-semibold text-ink-100 mb-2">Inferred Capabilities</h4>
                  <div className="space-y-1.5">
                    {inferredCapabilities.map((cap) => (
                      <div key={cap.capability} className="flex items-center gap-2 text-xs bg-ink-700 rounded-lg px-3 py-2 border border-ink-600">
                        <span className={`shrink-0 font-medium ${
                          cap.confidence >= 0.7 ? "text-emerald-300" :
                          cap.confidence >= 0.4 ? "text-yellow-300" : "text-ink-300"
                        }`}>
                          {cap.label}
                        </span>
                        <span className={`shrink-0 text-[10px] ${
                          cap.confidence >= 0.7 ? "text-emerald-400" :
                          cap.confidence >= 0.4 ? "text-yellow-400" : "text-ink-400"
                        }`}>
                          {Math.round(cap.confidence * 100)}%
                        </span>
                        <details className="group ml-auto">
                          <summary className="text-[10px] text-ink-400 cursor-pointer hover:text-ink-200 select-none">
                            evidence
                          </summary>
                          <div className="absolute mt-1 right-0 w-56 bg-ink-900 border border-ink-600 rounded-lg p-2 shadow-lg z-10">
                            {cap.evidence.map((ev, i) => (
                              <p key={i} className="text-[10px] text-ink-300 leading-relaxed">• {ev}</p>
                            ))}
                          </div>
                        </details>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Evidence graph traceability */}
              {evidenceGraph && evidenceGraph.nodes.length > 0 && (
                <EvidenceGraph data={evidenceGraph} />
              )}
            </>
          )}

          {view === "candidate" && (
            <>
              {/* Completeness overview */}
              {completeness && (
                <div className="bg-emerald-900/30 rounded-lg p-3 border border-emerald-700/40">
                  <div className="flex items-center gap-2 mb-1.5">
                    <CheckIcon className="w-3.5 h-3.5 text-emerald-400" />
                    <span className="text-xs font-semibold text-emerald-300">Resume Completeness</span>
                    <span className="text-[10px] text-emerald-400 ml-auto">{Math.round(completeness.score * 100)}%</span>
                  </div>
                  {completeness.strengths.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 mt-1">
                      {completeness.strengths.map((s) => (
                        <span key={s} className="text-[10px] text-emerald-300 bg-emerald-900/30 rounded-full px-2 py-0.5">{s}</span>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* Skill Maturity */}
              {skillMaturity && Object.keys(skillMaturity).length > 0 && (
                <div>
                  <h4 className="text-xs font-semibold text-ink-100 mb-2">Skill Depth</h4>
                  <div className="flex flex-wrap gap-1.5">
                    {Object.entries(skillMaturity).slice(0, 10).map(([name, info]) => (
                      <span key={name} className={`text-[10px] font-medium rounded-full px-2 py-0.5 ${
                        info.level === "expert" ? "bg-emerald-900/30 text-emerald-300" :
                        info.level === "advanced" ? "bg-silk-500/10 text-silk-300" :
                        info.level === "intermediate" ? "bg-amber-900/30 text-amber-300" :
                        "bg-ink-700 text-ink-200"
                      }`}>
                        {name} · {info.level} ({Math.round(info.confidence * 100)}%)
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Project Importance */}
              {projectImportance && projectImportance.project_count > 0 && (
                <details className="group">
                  <summary className="text-xs font-semibold text-ink-300 cursor-pointer hover:text-ink-100 select-none">
                    Projects ({projectImportance.project_count}) · avg {Math.round(projectImportance.average_score * 100)}% · top: {projectImportance.top_project}
                  </summary>
                  <div className="mt-2 space-y-2">
                    {projectImportance.projects.slice(0, 4).map((p, i) => (
                      <div key={i} className="text-xs bg-ink-700 rounded-lg p-2.5 border border-ink-600">
                        <div className="flex justify-between items-center mb-1">
                          <span className="font-medium text-ink-50">{p.heading}</span>
                          <span className="text-ink-300">{Math.round(p.composite_score * 100)}%</span>
                        </div>
                        <div className="flex flex-wrap gap-1">
                          {Object.entries(p.dimensions).filter(([, v]) => v > 0.3).map(([dim, v]) => (
                            <span key={dim} className="text-[10px] text-ink-300 bg-ink-800 rounded px-1.5 py-0.5 border border-ink-600">
                              {dim.replace("_", " ")} {Math.round(v * 100)}%
                            </span>
                          ))}
                        </div>
                        {p.detected_tech.length > 0 && (
                          <div className="flex flex-wrap gap-1 mt-1">
                            {p.detected_tech.map(t => (
                              <code key={t} className="text-[9px] bg-ink-800 text-ink-200 rounded px-1">{t}</code>
                            ))}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </details>
              )}

              {/* Recommendations */}
              {recommendations && recommendations.length > 0 && (
                <div>
                  <h4 className="text-xs font-semibold text-ink-100 mb-2">Recommendations</h4>
                  <div className="space-y-2">
                    {recommendations.slice(0, 5).map((rec, i) => (
                      <div key={i} className="text-xs bg-ink-700 rounded-lg p-2.5 border border-ink-600 flex items-start gap-2">
                        <span className={`mt-0.5 ${
                          rec.type === "skill" ? "text-yellow-400" :
                          rec.type === "role" ? "text-silk-400" : "text-emerald-400"
                        }`}>
                          {rec.type === "skill" ? "→" : rec.type === "role" ? "▸" : "◆"}
                        </span>
                        <div className="flex-1 min-w-0">
                          <p className="font-medium text-ink-50">{rec.recommendation}</p>
                          <p className="text-ink-300 mt-0.5">{rec.reason}</p>
                          {rec.courses.length > 0 && (
                            <div className="flex flex-wrap gap-1.5 mt-1">
                              {rec.courses.map((c, ci) => (
                                <span key={ci} className="text-[9px] bg-ink-800 text-ink-200 border border-ink-600 rounded px-1.5 py-0.5">
                                  {c.name} ({c.platform})
                                </span>
                              ))}
                            </div>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Score explanation for candidates */}
              {scoreBreakdown && (
                <div>
                  <h4 className="text-xs font-semibold text-ink-100 mb-2">How Your Score Breaks Down</h4>
                  <div className="space-y-2">
                    {scoreBreakdown.judge_breakdowns.map((b) => (
                      <div key={b.key} className="flex items-center gap-2">
                        <span className="text-xs text-ink-300 w-20 shrink-0">{b.label}</span>
                        <div className="flex-1 bg-ink-600 rounded-full h-2 overflow-hidden">
                          <div
                            className={`h-full rounded-full transition-all ${
                              b.level === "strong" ? "bg-emerald-400" :
                              b.level === "moderate" ? "bg-yellow-400" : "bg-red-400"
                            }`}
                            style={{ width: `${Math.round(b.score * 100)}%` }}
                          />
                        </div>
                        <span className="text-[11px] font-medium text-ink-200 w-8 text-right">{Math.round(b.score * 100)}%</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Improvements */}
              {completeness && completeness.improvements.length > 0 && (
                <div>
                  <h4 className="text-xs font-semibold text-ink-100 mb-2">Resume Improvements</h4>
                  <ul className="space-y-1">
                    {completeness.improvements.map((imp, i) => (
                      <li key={i} className="text-xs text-ink-200 flex gap-2">
                        <span className="text-amber-400">→</span>{imp}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </>
          )}
        </div>
      </div>

      {/* Suggestions (shown in both views) */}
      {suggestions.length > 0 && (
        <div className="mt-4 bg-ink-800 rounded-xl border border-ink-600 shadow-sm p-5">
          <h3 className="text-sm font-semibold text-ink-50 mb-3">
            {view === "recruiter" ? "Recruiter Notes" : "Growth Suggestions"}
          </h3>
          <SuggestionList suggestions={suggestions} />
        </div>
      )}
    </div>
  );
}
