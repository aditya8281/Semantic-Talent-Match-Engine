"""
Evidence Graph — traceability for every inference in the analysis.

Shows the chain: raw text → entity extraction → inference → score contribution.
Every step records its source, confidence, and supporting evidence.

Output: a directed graph of evidence nodes that can be rendered as
expandable trace paths in the frontend.
"""

from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)


# ── Evidence node types ─────────────────────────────────────────────────

class EvidenceNode:
    """A single node in the evidence graph — one fact or inference."""

    __slots__ = (
        "id", "type", "label", "source", "confidence",
        "evidence_text", "children", "metadata",
    )

    def __init__(
        self,
        node_id: str,
        node_type: str,
        label: str,
        source: str,
        confidence: float = 0.0,
        evidence_text: str | None = None,
        children: list | None = None,
        metadata: dict | None = None,
    ):
        self.id = node_id
        self.type = node_type
        self.label = label
        self.source = source
        self.confidence = confidence
        self.evidence_text = evidence_text
        self.children = children or []
        self.metadata = metadata or {}

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type,
            "label": self.label,
            "source": self.source,
            "confidence": round(self.confidence, 3),
            "evidence_text": self.evidence_text,
            "children": [c if isinstance(c, dict) else c.to_dict() for c in self.children],
            "metadata": self.metadata,
        }


def build_evidence_graph(
    resume_text: str,
    resume_profile: Any | None = None,
    skill_maturity: dict | None = None,
    project_importance: dict | None = None,
    contradictions: dict | None = None,
    candidate_persona: dict | None = None,
    jd_intent: dict | None = None,
) -> dict:
    """Build an evidence tree tracing every inference back to source text.

    Returns:
        {
            "nodes": [EvidenceNode.to_dict()],
            "entity_count": int,
            "inference_count": int,
            "root_nodes": [str],  # top-level node IDs
        }
    """
    nodes: list[dict] = []
    node_id_counter = [0]

    def next_id(prefix: str = "ev") -> str:
        node_id_counter[0] += 1
        return f"{prefix}_{node_id_counter[0]}"

    root_nodes: list[str] = []

    # ── 1. Raw text roots ──────────────────────────────────────────
    if resume_profile and hasattr(resume_profile, "sections"):
        for section in resume_profile.sections[:6]:
            nid = next_id("sec")
            snippet = section.content[:120].replace("\n", " ")
            nodes.append({
                "id": nid,
                "type": "section",
                "label": section.heading or section.type or "Section",
                "source": "resume_text",
                "confidence": 0.95,
                "evidence_text": snippet,
                "children": [],
                "metadata": {"section_type": section.type},
            })
            root_nodes.append(nid)

    # ── 2. Entities extracted ──────────────────────────────────────
    if resume_profile and hasattr(resume_profile, "get_all_entity_names"):
        entities = resume_profile.get_all_entity_names()
        for ent_name in entities[:15]:
            nid = next_id("ent")
            nodes.append({
                "id": nid,
                "type": "entity",
                "label": ent_name,
                "source": "extractor",
                "confidence": 0.8,
                "evidence_text": f"Extracted entity: {ent_name}",
                "children": [],
                "metadata": {},
            })
            root_nodes.append(nid)

    # ── 3. Skill maturity inferences ───────────────────────────────
    if skill_maturity:
        for skill_name, info in list(skill_maturity.items())[:8]:
            nid = next_id("skill")
            children: list[dict] = []
            for ev in info.get("evidence", [])[:3]:
                cnid = next_id("evid")
                children.append({
                    "id": cnid,
                    "type": "evidence",
                    "label": ev,
                    "source": "resume_text",
                    "confidence": info.get("confidence", 0.5),
                    "evidence_text": f"Found in section: {ev}",
                    "children": [],
                    "metadata": {},
                })

            nodes.append({
                "id": nid,
                "type": "inference",
                "label": f"Skill: {skill_name} ({info.get('level', 'unknown')})",
                "source": "skill_maturity",
                "confidence": info.get("confidence", 0.5),
                "evidence_text": f"Frequency: {info.get('frequency', 0)}, Sections: {', '.join(info.get('section_types', []))}",
                "children": children,
                "metadata": {"level": info.get("level"), "frequency": info.get("frequency")},
            })
            root_nodes.append(nid)

    # ── 4. Project importance ──────────────────────────────────────
    if project_importance and project_importance.get("projects"):
        for proj in project_importance["projects"][:4]:
            nid = next_id("proj")
            tech_children = []
            for tech in proj.get("detected_tech", [])[:4]:
                cnid = next_id("tech")
                tech_children.append({
                    "id": cnid,
                    "type": "technology",
                    "label": tech,
                    "source": "project_text",
                    "confidence": 0.7,
                    "evidence_text": f"Detected tech: {tech}",
                    "children": [],
                    "metadata": {},
                })

            nodes.append({
                "id": nid,
                "type": "inference",
                "label": f"Project: {proj.get('heading', 'Untitled')}",
                "source": "project_scorer",
                "confidence": proj.get("composite_score", 0.5),
                "evidence_text": f"Composite: {proj.get('composite_score', 0):.0%}",
                "children": tech_children,
                "metadata": {"composite_score": proj.get("composite_score")},
            })
            root_nodes.append(nid)

    # ── 5. Contradiction warnings ──────────────────────────────────
    if contradictions and contradictions.get("flags"):
        for flag in contradictions["flags"][:4]:
            nid = next_id("contra")
            nodes.append({
                "id": nid,
                "type": "warning",
                "label": f"Contradiction: {flag.get('type', 'unknown')}",
                "source": "contradiction_detector",
                "confidence": flag.get("confidence", 0.5),
                "evidence_text": flag.get("detail", ""),
                "children": [],
                "metadata": {"skill": flag.get("skill")},
            })
            root_nodes.append(nid)

    # ── 6. Persona inference ───────────────────────────────────────
    if candidate_persona:
        nid = next_id("persona")
        pers_children = []
        for strength in candidate_persona.get("strengths", [])[:4]:
            cnid = next_id("str")
            pers_children.append({
                "id": cnid,
                "type": "inference",
                "label": strength,
                "source": "persona_inference",
                "confidence": candidate_persona.get("confidence", 0.5),
                "evidence_text": f"Inferred strength: {strength}",
                "children": [],
                "metadata": {},
            })
        nodes.append({
            "id": nid,
            "type": "inference",
            "label": f"Persona: {candidate_persona.get('primary_role', 'unknown')}",
            "source": "persona_extractor",
            "confidence": candidate_persona.get("confidence", 0.5),
            "evidence_text": f"Roles: {', '.join(candidate_persona.get('secondary_roles', []) or [])}",
            "children": pers_children,
            "metadata": {
                "primary_role": candidate_persona.get("primary_role"),
                "experience_level": candidate_persona.get("experience_level"),
            },
        })
        root_nodes.append(nid)

    return {
        "nodes": nodes,
        "entity_count": len([n for n in nodes if n["type"] == "entity"]),
        "inference_count": len([n for n in nodes if n["type"] == "inference"]),
        "root_nodes": root_nodes,
    }
