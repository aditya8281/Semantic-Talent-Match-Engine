"use client";

import { StarIcon, HeartIcon, AlertIcon, CheckIcon } from "./Icons";
import type { ReactNode } from "react";

interface ArchetypeBadgeProps {
  archetype: string;
  confidence: number;
}

interface ArchetypeConfig {
  label: string;
  color: string;
  bg: string;
  icon: ReactNode;
}

const ARCHETYPE_CONFIG: Record<string, ArchetypeConfig> = {
  strong_match: {
    label: "Strong Match",
    color: "text-emerald-300",
    bg: "bg-emerald-900/30 border-emerald-700/40",
    icon: <CheckIcon className="w-3.5 h-3.5 text-emerald-400" />,
  },
  skills_first: {
    label: "Skills-First",
    color: "text-silk-300",
    bg: "bg-silk-500/10 border-silk-500/30",
    icon: <StarIcon className="w-3.5 h-3.5 text-silk-400" />,
  },
  conceptual_match: {
    label: "Conceptual Match",
    color: "text-indigo-300",
    bg: "bg-indigo-900/30 border-indigo-700/40",
    icon: <StarIcon className="w-3.5 h-3.5 text-indigo-400" />,
  },
  rising_talent: {
    label: "Rising Talent",
    color: "text-purple-300",
    bg: "bg-purple-900/30 border-purple-700/40",
    icon: <HeartIcon className="w-3.5 h-3.5 text-purple-400" />,
  },
  career_changer: {
    label: "Career Changer",
    color: "text-amber-300",
    bg: "bg-amber-900/30 border-amber-700/40",
    icon: <AlertIcon className="w-3.5 h-3.5 text-amber-400" />,
  },
  overqualified: {
    label: "Overqualified",
    color: "text-orange-300",
    bg: "bg-orange-900/30 border-orange-700/40",
    icon: <AlertIcon className="w-3.5 h-3.5 text-orange-400" />,
  },
  domain_expert: {
    label: "Domain Expert",
    color: "text-teal-300",
    bg: "bg-teal-900/30 border-teal-700/40",
    icon: <HeartIcon className="w-3.5 h-3.5 text-teal-400" />,
  },
  mismatch: {
    label: "Limited Alignment",
    color: "text-ink-200",
    bg: "bg-ink-700 border-ink-600",
    icon: <AlertIcon className="w-3.5 h-3.5 text-ink-300" />,
  },
};

export default function ArchetypeBadge({ archetype, confidence }: ArchetypeBadgeProps) {
  const raw = ARCHETYPE_CONFIG[archetype] ?? ARCHETYPE_CONFIG["mismatch"];
  const cfg = (raw ?? ARCHETYPE_CONFIG["mismatch"])!;

  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-xs font-medium ${cfg.color} ${cfg.bg}`}>
      {cfg.icon}
      {cfg.label}
      <span className="opacity-60 mx-0.5">&middot;</span>
      <span className="opacity-75">{Math.round(confidence * 100)}% confidence</span>
    </span>
  );
}
