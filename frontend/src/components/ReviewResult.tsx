import CompatibilityGauge from "./CompatibilityGauge";
import SkillMatchPanel from "./SkillMatchPanel";
import SuggestionList from "./SuggestionList";
import ArchetypeBadge from "./ArchetypeBadge";
import { ClockIcon, GraduationIcon, StarIcon, CheckIcon, ArrowRightIcon } from "./Icons";
import { useState, type ReactNode } from "react";
import type {
  MetaJudgeInfo, CandidatePersonaInfo, JDIntentInfo,
  SkillMaturityInfo, ProjectImportanceInfo, ContradictionsInfo,
  CompletenessInfo, ScoreBreakdown, ConfidenceMetadata, AdaptiveScoringInfo,
  SelfEvalInfo, RecommendationItem,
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
}

function InfoChip({ icon, label }: { icon: ReactNode; label: string }) {
  return (
    <span className="inline-flex items-center gap-1.5 text-xs font-medium text-gray-600 bg-gray-100 rounded-full px-3 py-1">
      <span className="text-gray-400" aria-hidden="true">{icon}</span>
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
        <h2 className="text-lg font-semibold text-gray-800">Analysis Results</h2>

        {/* View toggle */}
        <div className="flex bg-gray-100 rounded-lg p-0.5 text-xs font-medium" role="tablist">
          <button
            role="tab"
            aria-selected={view === "recruiter"}
            onClick={() => setView("recruiter")}
            className={`px-3 py-1.5 rounded-md transition-all ${
              view === "recruiter" ? "bg-white text-blue-700 shadow-sm" : "text-gray-500 hover:text-gray-700"
            }`}
          >
            Recruiter View
          </button>
          <button
            role="tab"
            aria-selected={view === "candidate"}
            onClick={() => setView("candidate")}
            className={`px-3 py-1.5 rounded-md transition-all ${
              view === "candidate" ? "bg-white text-blue-700 shadow-sm" : "text-gray-500 hover:text-gray-700"
            }`}
          >
            Candidate View
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Score gauge + archetype */}
        <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6 flex flex-col items-center justify-center gap-3">
          <CompatibilityGauge score={score} />
          {metaJudge && (
            <ArchetypeBadge archetype={metaJudge.archetype} confidence={metaJudge.confidence} />
          )}
        </div>

        {/* Explanation + metadata */}
        <div className="md:col-span-2 bg-white rounded-xl border border-gray-200 shadow-sm p-5 space-y-4">
          {view === "recruiter" && (
            <>
              <p className="text-sm text-gray-700 leading-relaxed">{explanation}</p>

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
                <div className="bg-blue-50 rounded-lg p-3 border border-blue-100">
                  <div className="flex items-center gap-2 mb-1.5">
                    <StarIcon className="w-3.5 h-3.5 text-blue-600" />
                    <span className="text-xs font-semibold text-blue-800">Candidate Persona</span>
                    <span className="text-[10px] text-blue-500 ml-auto">
                      {Math.round(candidatePersona.confidence * 100)}% confidence
                    </span>
                  </div>
                  <p className="text-sm font-semibold text-blue-900">
                    {candidatePersona.primary_role}
                    {candidatePersona.secondary_roles.length > 0 && (
                      <span className="font-normal text-blue-700">
                        {" · "}{candidatePersona.secondary_roles.join(", ")}
                      </span>
                    )}
                  </p>
                  {candidatePersona.strengths.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 mt-1.5">
                      {candidatePersona.strengths.map((s) => (
                        <span key={s} className="text-[10px] font-medium text-blue-700 bg-blue-100 rounded-full px-2 py-0.5">
                          {s}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* JD Intent */}
              {jdIntent && jdIntent.primary_intent && (
                <div className="bg-indigo-50 rounded-lg p-3 border border-indigo-100">
                  <div className="flex items-center gap-2 mb-1.5">
                    <ArrowRightIcon className="w-3.5 h-3.5 text-indigo-600" />
                    <span className="text-xs font-semibold text-indigo-800">Role Intent</span>
                    <span className="text-[10px] text-indigo-500 ml-auto">
                      {Math.round(jdIntent.confidence * 100)}% confidence
                    </span>
                  </div>
                  <p className="text-sm font-semibold text-indigo-900">
                    {INTENT_LABELS[jdIntent.primary_intent] ?? jdIntent.primary_intent}
                    {jdIntent.required_depth && (
                      <span className="font-normal text-indigo-700">
                        {" · "}{jdIntent.required_depth.replace("_", " ")} depth
                      </span>
                    )}
                  </p>
                  {jdIntent.key_actions.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 mt-1.5">
                      {jdIntent.key_actions.slice(0, 4).map((a) => (
                        <span key={a} className="text-[10px] font-medium text-indigo-700 bg-indigo-100 rounded-full px-2 py-0.5">
                          {a}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* Confidence metadata */}
              {confidence && (
                <div>
                  <h4 className="text-xs font-semibold text-gray-700 mb-2">Confidence</h4>
                  <div className="flex flex-wrap gap-2">
                    {confidence.persona !== null && (
                      <span className="text-[10px] bg-gray-100 text-gray-600 rounded-full px-2 py-0.5">
                        Persona: {Math.round(confidence.persona * 100)}%
                      </span>
                    )}
                    {confidence.jd_intent !== null && (
                      <span className="text-[10px] bg-gray-100 text-gray-600 rounded-full px-2 py-0.5">
                        Intent: {Math.round(confidence.jd_intent * 100)}%
                      </span>
                    )}
                    {confidence.meta_judge !== null && (
                      <span className="text-[10px] bg-gray-100 text-gray-600 rounded-full px-2 py-0.5">
                        Meta: {Math.round(confidence.meta_judge * 100)}%
                      </span>
                    )}
                    {confidence.completeness !== null && (
                      <span className="text-[10px] bg-gray-100 text-gray-600 rounded-full px-2 py-0.5">
                        Completeness: {Math.round(confidence.completeness * 100)}%
                      </span>
                    )}
                  </div>
                </div>
              )}

              {/* Adaptive weights */}
              {adaptiveScoring && (
                <details className="group">
                  <summary className="text-xs font-semibold text-gray-500 cursor-pointer hover:text-gray-700 select-none">
                    Scoring weights · {adaptiveScoring.role_type ?? "default"} · {adaptiveScoring.intent ?? "general"}
                  </summary>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {Object.entries(adaptiveScoring.weights).map(([key, w]) => (
                      <span key={key} className="text-[10px] bg-gray-50 text-gray-500 rounded px-1.5 py-0.5 border border-gray-100">
                        {key}: {Math.round(w * 100)}%
                      </span>
                    ))}
                  </div>
                </details>
              )}

              {/* Self-evaluation */}
              {evaluation && evaluation.warnings.length + evaluation.inconsistencies.length > 0 && (
                <div className="bg-red-50 rounded-lg p-3 border border-red-200">
                  <div className="flex items-center gap-2 mb-1.5">
                    <span className="text-red-600 text-xs font-semibold">Analysis Quality</span>
                    <span className="text-[10px] text-red-500 ml-auto">{Math.round(evaluation.quality_score * 100)}%</span>
                  </div>
                  {evaluation.warnings.map((w, i) => (
                    <p key={i} className="text-[11px] text-red-700 flex gap-1.5 mb-1">
                      <span>⚠</span><span>{w}</span>
                    </p>
                  ))}
                  {evaluation.inconsistencies.map((inc, i) => (
                    <p key={i} className="text-[11px] text-amber-700 flex gap-1.5 mb-1">
                      <span>!</span><span>{inc}</span>
                    </p>
                  ))}
                </div>
              )}

              {/* Contradictions */}
              {contradictions && contradictions.total > 0 && (
                <div className="bg-amber-50 rounded-lg p-3 border border-amber-200">
                  <div className="flex items-center gap-2 mb-1.5">
                    <span className="text-amber-600 text-xs font-semibold">⚠ Contradictions</span>
                    <span className="text-[10px] text-amber-500 ml-auto">{contradictions.total} found · {contradictions.high_confidence} high confidence</span>
                  </div>
                  <ul className="space-y-1">
                    {contradictions.flags.slice(0, 4).map((f, i) => (
                      <li key={i} className="text-[11px] text-amber-800 flex gap-1.5">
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
                  <h4 className="text-xs font-semibold text-gray-700 mb-2">Judge Scores</h4>
                  <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
                    {judgeLabels.map(([key, label]) => {
                      const v = judgeScores[key];
                      return (
                        <div key={key} className="flex flex-col items-center gap-0.5">
                          <span className="text-xs text-gray-500">{label}</span>
                          <div className="w-full bg-gray-100 rounded-full h-2 overflow-hidden">
                            <div
                              className="h-full rounded-full bg-blue-500 transition-all"
                              style={{ width: `${Math.round(v * 100)}%` }}
                            />
                          </div>
                          <span className="text-[11px] font-medium text-gray-700">{Math.round(v * 100)}%</span>
                        </div>
                      );
                    })}
                  </div>
                  {scoreBreakdown && (
                    <details className="group mt-2">
                      <summary className="text-xs font-medium text-gray-500 cursor-pointer hover:text-gray-700 select-none">
                        Score drivers &amp; concerns
                      </summary>
                      <div className="mt-2 space-y-1.5 text-xs text-gray-600">
                        {scoreBreakdown.key_drivers.map((d, i) => (
                          <p key={i} className="flex gap-1.5"><span className="text-green-600">▲</span>{d}</p>
                        ))}
                        {scoreBreakdown.concerns.map((c, i) => (
                          <p key={i} className="flex gap-1.5"><span className="text-amber-600">▼</span>{c}</p>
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
                  <summary className="text-xs font-semibold text-gray-600 cursor-pointer hover:text-gray-800 select-none">
                    Skill Evidence ({skillBreakdown.length})
                  </summary>
                  <ul className="mt-2 space-y-1">
                    {skillBreakdown.map((ev, i) => (
                      <li key={i} className="text-xs text-gray-600 leading-relaxed pl-2 border-l-2 border-gray-200">{ev}</li>
                    ))}
                  </ul>
                </details>
              )}
            </>
          )}

          {view === "candidate" && (
            <>
              {/* Completeness overview */}
              {completeness && (
                <div className="bg-green-50 rounded-lg p-3 border border-green-100">
                  <div className="flex items-center gap-2 mb-1.5">
                    <CheckIcon className="w-3.5 h-3.5 text-green-600" />
                    <span className="text-xs font-semibold text-green-800">Resume Completeness</span>
                    <span className="text-[10px] text-green-500 ml-auto">{Math.round(completeness.score * 100)}%</span>
                  </div>
                  {completeness.strengths.length > 0 && (
                    <div className="flex flex-wrap gap-1.5 mt-1">
                      {completeness.strengths.map((s) => (
                        <span key={s} className="text-[10px] text-green-700 bg-green-100 rounded-full px-2 py-0.5">{s}</span>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* Skill Maturity */}
              {skillMaturity && Object.keys(skillMaturity).length > 0 && (
                <div>
                  <h4 className="text-xs font-semibold text-gray-700 mb-2">Skill Depth</h4>
                  <div className="flex flex-wrap gap-1.5">
                    {Object.entries(skillMaturity).slice(0, 10).map(([name, info]) => (
                      <span key={name} className={`text-[10px] font-medium rounded-full px-2 py-0.5 ${
                        info.level === "expert" ? "bg-green-100 text-green-800" :
                        info.level === "advanced" ? "bg-blue-100 text-blue-800" :
                        info.level === "intermediate" ? "bg-yellow-100 text-yellow-800" :
                        "bg-gray-100 text-gray-600"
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
                  <summary className="text-xs font-semibold text-gray-600 cursor-pointer hover:text-gray-800 select-none">
                    Projects ({projectImportance.project_count}) · avg {Math.round(projectImportance.average_score * 100)}% · top: {projectImportance.top_project}
                  </summary>
                  <div className="mt-2 space-y-2">
                    {projectImportance.projects.slice(0, 4).map((p, i) => (
                      <div key={i} className="text-xs bg-gray-50 rounded-lg p-2.5 border border-gray-100">
                        <div className="flex justify-between items-center mb-1">
                          <span className="font-medium text-gray-800">{p.heading}</span>
                          <span className="text-gray-500">{Math.round(p.composite_score * 100)}%</span>
                        </div>
                        <div className="flex flex-wrap gap-1">
                          {Object.entries(p.dimensions).filter(([, v]) => v > 0.3).map(([dim, v]) => (
                            <span key={dim} className="text-[10px] text-gray-500 bg-white rounded px-1.5 py-0.5 border border-gray-100">
                              {dim.replace("_", " ")} {Math.round(v * 100)}%
                            </span>
                          ))}
                        </div>
                        {p.detected_tech.length > 0 && (
                          <div className="flex flex-wrap gap-1 mt-1">
                            {p.detected_tech.map(t => (
                              <code key={t} className="text-[9px] bg-gray-200 text-gray-600 rounded px-1">{t}</code>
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
                  <h4 className="text-xs font-semibold text-gray-700 mb-2">Recommendations</h4>
                  <div className="space-y-2">
                    {recommendations.slice(0, 5).map((rec, i) => (
                      <div key={i} className="text-xs bg-gray-50 rounded-lg p-2.5 border border-gray-100 flex items-start gap-2">
                        <span className={`mt-0.5 ${
                          rec.type === "skill" ? "text-yellow-500" :
                          rec.type === "role" ? "text-blue-500" : "text-green-500"
                        }`}>
                          {rec.type === "skill" ? "→" : rec.type === "role" ? "▸" : "◆"}
                        </span>
                        <div className="flex-1 min-w-0">
                          <p className="font-medium text-gray-800">{rec.recommendation}</p>
                          <p className="text-gray-500 mt-0.5">{rec.reason}</p>
                          {rec.courses.length > 0 && (
                            <div className="flex flex-wrap gap-1.5 mt-1">
                              {rec.courses.map((c, ci) => (
                                <span key={ci} className="text-[9px] bg-white text-gray-500 border border-gray-200 rounded px-1.5 py-0.5">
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
                  <h4 className="text-xs font-semibold text-gray-700 mb-2">How Your Score Breaks Down</h4>
                  <div className="space-y-2">
                    {scoreBreakdown.judge_breakdowns.map((b) => (
                      <div key={b.key} className="flex items-center gap-2">
                        <span className="text-xs text-gray-500 w-20 shrink-0">{b.label}</span>
                        <div className="flex-1 bg-gray-100 rounded-full h-2 overflow-hidden">
                          <div
                            className={`h-full rounded-full transition-all ${
                              b.level === "strong" ? "bg-green-500" :
                              b.level === "moderate" ? "bg-yellow-500" : "bg-red-400"
                            }`}
                            style={{ width: `${Math.round(b.score * 100)}%` }}
                          />
                        </div>
                        <span className="text-[11px] font-medium text-gray-600 w-8 text-right">{Math.round(b.score * 100)}%</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Improvements */}
              {completeness && completeness.improvements.length > 0 && (
                <div>
                  <h4 className="text-xs font-semibold text-gray-700 mb-2">Resume Improvements</h4>
                  <ul className="space-y-1">
                    {completeness.improvements.map((imp, i) => (
                      <li key={i} className="text-xs text-gray-600 flex gap-2">
                        <span className="text-amber-500">→</span>{imp}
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
        <div className="mt-4 bg-white rounded-xl border border-gray-200 shadow-sm p-5">
          <h3 className="text-sm font-semibold text-gray-800 mb-3">
            {view === "recruiter" ? "Recruiter Notes" : "Growth Suggestions"}
          </h3>
          <SuggestionList suggestions={suggestions} />
        </div>
      )}
    </div>
  );
}
