"""
JD Intent Understanding — infers what a recruiter is really asking for.

Instead of keyword matching, classifies the job description into intent
categories that capture the nature of the work:
  - BUILD: create something new from scratch
  - IMPROVE: optimize or extend existing systems
  - DEPLOY: ship, release, operationalize
  - RESEARCH: investigate, experiment, prototype
  - MAINTAIN: support, sustain, operate
  - EVALUATE: test, assess, verify

Each JD gets an intent profile that complements the CandidatePersona.
Matching then compares "what this role wants" against "who this person is".

Usage:
    intent = IntentClassifier().classify(jd_text)
    # → JDIntent(primary="build", ..., confidence=0.87)
"""

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# ── Intent action keywords ─────────────────────────────────────────────
# Verbs and phrases that signal each intent, with weight per keyword.

INTENT_SIGNALS: dict[str, list[tuple[str, float]]] = {
    "build": [
        ("build", 1.0), ("develop", 1.0), ("create", 1.0), ("implement", 0.9),
        ("design", 0.9), ("architect", 0.9), ("write", 0.7), ("code", 0.8),
        ("construct", 0.9), ("establish", 0.8), ("foundation", 0.7),
        ("greenfield", 1.0), ("from scratch", 1.0), ("new system", 0.8),
        ("prototype", 0.7),
    ],
    "improve": [
        ("improve", 1.0), ("optimize", 1.0), ("enhance", 1.0), ("refactor", 1.0),
        ("upgrade", 0.9), ("scale", 0.9), ("speed up", 0.9), ("reduce latency", 0.9),
        ("performance", 0.7), ("efficiency", 0.7), ("modernize", 0.9),
        ("migrate", 0.8), ("rearchitect", 0.9), ("reliability", 0.7),
        ("iterat", 0.6), ("increment", 0.6),
    ],
    "deploy": [
        ("deploy", 1.0), ("release", 1.0), ("ship", 1.0), ("launch", 0.9),
        ("ci/cd", 0.9), ("continuous integration", 0.8), ("delivery", 0.8),
        ("pipeline", 0.7), ("production", 0.7), ("monitoring", 0.7),
        ("rollout", 0.9), ("operationalize", 1.0), ("infrastructure", 0.6),
    ],
    "research": [
        ("research", 1.0), ("experiment", 0.9), ("investigate", 0.9),
        ("explore", 0.8), ("novel", 0.9), ("state of the art", 1.0),
        ("cutting-edge", 0.9), ("frontier", 0.8), ("publication", 0.9),
        ("paper", 0.7), ("prototype", 0.6), ("feasibility", 0.8),
        ("sota", 0.9), ("breakthrough", 0.8), ("hypothesis", 0.7),
    ],
    "maintain": [
        ("maintain", 1.0), ("support", 0.9), ("operate", 0.9), ("troubleshoot", 0.9),
        ("bug fix", 0.9), ("incident", 0.8), ("on-call", 0.8),
        ("sla", 0.8), ("uptime", 0.8), ("stability", 0.8),
        ("legacy", 0.7), ("sustain", 0.9), ("operational", 0.7),
        ("run", 0.5), ("keep", 0.4),
    ],
    "evaluate": [
        ("test", 0.8), ("evaluate", 1.0), ("validate", 0.9), ("verify", 0.9),
        ("quality assurance", 0.9), ("qa", 0.8), ("benchmark", 0.9),
        ("measure", 0.7), ("analyze", 0.6), ("audit", 0.8),
        ("review", 0.6), ("inspect", 0.7), ("regression", 0.7),
        ("coverage", 0.6), ("metric", 0.6),
    ],
}

# ── Depth signals ──────────────────────────────────────────────────────
# How deep of expertise the role demands

DEPTH_SIGNALS: dict[str, list[str]] = {
    "conceptual": [
        "familiarity with", "understanding of", "knowledge of",
        "awareness", "exposure to", "basic knowledge",
    ],
    "hands_on": [
        "hands-on", "practical experience", "build", "implement",
        "develop", "code", "programming", "engineering",
    ],
    "expert": [
        "expert", "deep expertise", "advanced", "lead", "principal",
        "staff", "specialist", "mastery", "guru", "authority",
    ],
}

# ── Role keywords ──────────────────────────────────────────────────────
# Map JD text patterns to role categories (complements existing category classification)

ROLE_KEYWORDS: dict[str, list[str]] = {
    "ai_engineer": ["ai engineer", "artificial intelligence engineer"],
    "ml_engineer": ["ml engineer", "machine learning engineer", "mlops"],
    "nlp_engineer": ["nlp engineer", "nlp scientist", "speech"],
    "backend_engineer": ["backend", "back-end", "server side", "api engineer"],
    "frontend_engineer": ["frontend", "front-end", "ui engineer", "react developer"],
    "full_stack": ["full stack", "full-stack", "fullstack"],
    "data_engineer": ["data engineer", "etl", "data pipeline"],
    "data_scientist": ["data scientist", "data science"],
    "devops_engineer": ["devops", "sre", "site reliability", "platform engineer"],
    "security_engineer": ["security engineer", "infosec", "cybersecurity"],
    "research_scientist": ["research scientist", "applied scientist", "research engineer"],
}


class JDIntent:
    """Structured intent understanding for a job description."""

    __slots__ = (
        "primary_intent",
        "secondary_intents",
        "required_depth",
        "key_actions",
        "role_type",
        "confidence",
    )

    def __init__(
        self,
        primary_intent: str | None = None,
        secondary_intents: list[str] | None = None,
        required_depth: str | None = None,
        key_actions: list[str] | None = None,
        role_type: str | None = None,
        confidence: float = 0.5,
    ):
        self.primary_intent = primary_intent
        self.secondary_intents = secondary_intents or []
        self.required_depth = required_depth
        self.key_actions = key_actions or []
        self.role_type = role_type
        self.confidence = confidence

    def to_dict(self) -> dict[str, Any]:
        return {s: getattr(self, s) for s in self.__slots__}

    @classmethod
    def from_dict(cls, d: dict) -> JDIntent:
        return cls(**{k: d.get(k) for k in cls.__slots__})


class IntentClassifier:
    """Classify a job description into structured intent."""

    def __init__(self):
        self._intent_patterns: dict[str, list[re.Pattern]] = {}
        for intent, signals in INTENT_SIGNALS.items():
            self._intent_patterns[intent] = [
                re.compile(rf"\b{re.escape(word)}\b", re.IGNORECASE)
                for word, _ in signals
            ]
            # Also add weighted patterns
        self._weight_map = {
            intent: {word.lower(): weight for word, weight in signals}
            for intent, signals in INTENT_SIGNALS.items()
        }

    def classify(self, text: str) -> JDIntent:
        """Classify a job description into intent categories."""
        lower = text.lower()

        # Score each intent
        scores: dict[str, float] = {}
        for intent, words in self._weight_map.items():
            score = 0.0
            for word, weight in words.items():
                if word in lower:
                    score += weight
            if score > 0:
                scores[intent] = score

        if not scores:
            return JDIntent(primary_intent="build", confidence=0.5)

        # Primary and secondary intents
        ranked = sorted(scores.items(), key=lambda x: -x[1])
        primary = ranked[0][0]
        secondary = [k for k, _ in ranked[1:4]]

        # Confidence: how dominant the top intent is
        total = sum(scores.values())
        top_score = scores[primary]
        confidence = min(0.5 + (top_score / total - 1.0 / len(scores)) * 2, 0.95) if total > 0 else 0.5

        # Depth classification
        depth = self._classify_depth(lower)

        # Key actions
        key_actions = [w for w in self._weight_map.get(primary, {}) if w in lower][:5]

        # Role type
        role_type = self._classify_role(lower)

        return JDIntent(
            primary_intent=primary,
            secondary_intents=secondary,
            required_depth=depth,
            key_actions=key_actions,
            role_type=role_type,
            confidence=round(max(0.0, min(1.0, confidence)), 4),
        )

    def _classify_depth(self, lower: str) -> str:
        """Determine the depth of expertise required."""
        expert_matches = sum(1 for s in DEPTH_SIGNALS["expert"] if s in lower)
        hands_on_matches = sum(1 for s in DEPTH_SIGNALS["hands_on"] if s in lower)
        conceptual_matches = sum(1 for s in DEPTH_SIGNALS["conceptual"] if s in lower)

        if expert_matches >= 2:
            return "expert"
        if hands_on_matches >= 2:
            return "hands_on"
        if conceptual_matches >= 2:
            return "conceptual"
        # Default based on intent weight
        return "hands_on"

    def _classify_role(self, lower: str) -> str | None:
        """Identify the specific role type from the JD text."""
        for role, keywords in ROLE_KEYWORDS.items():
            for kw in keywords:
                if kw in lower:
                    return role
        return None
