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
    color: "text-emerald-800",
    bg: "bg-emerald-50 border-emerald-200",
    icon: <CheckIcon className="w-3.5 h-3.5 text-emerald-600" />,
  },
  skills_first: {
    label: "Skills-First",
    color: "text-blue-800",
    bg: "bg-blue-50 border-blue-200",
    icon: <StarIcon className="w-3.5 h-3.5 text-blue-600" />,
  },
  conceptual_match: {
    label: "Conceptual Match",
    color: "text-indigo-800",
    bg: "bg-indigo-50 border-indigo-200",
    icon: <StarIcon className="w-3.5 h-3.5 text-indigo-600" />,
  },
  rising_talent: {
    label: "Rising Talent",
    color: "text-purple-800",
    bg: "bg-purple-50 border-purple-200",
    icon: <HeartIcon className="w-3.5 h-3.5 text-purple-600" />,
  },
  career_changer: {
    label: "Career Changer",
    color: "text-amber-800",
    bg: "bg-amber-50 border-amber-200",
    icon: <AlertIcon className="w-3.5 h-3.5 text-amber-600" />,
  },
  overqualified: {
    label: "Overqualified",
    color: "text-orange-800",
    bg: "bg-orange-50 border-orange-200",
    icon: <AlertIcon className="w-3.5 h-3.5 text-orange-600" />,
  },
  domain_expert: {
    label: "Domain Expert",
    color: "text-teal-800",
    bg: "bg-teal-50 border-teal-200",
    icon: <HeartIcon className="w-3.5 h-3.5 text-teal-600" />,
  },
  mismatch: {
    label: "Limited Alignment",
    color: "text-gray-700",
    bg: "bg-gray-50 border-gray-200",
    icon: <AlertIcon className="w-3.5 h-3.5 text-gray-500" />,
  },
};

export default function ArchetypeBadge({ archetype, confidence }: ArchetypeBadgeProps) {
  // noUncheckedIndexedAccess makes bracket access return T|undefined even for known keys.
  // The fallback guarantees we always have a valid config.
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
