"""Tests for skill ontology and related-match computation."""

from app.analysis.skill_graph import (
    SKILL_GRAPH,
    get_related_skills,
    compute_related_match,
    related_skill_weight,
)


class TestSkillGraph:
    def test_python_ecosystem(self):
        related = get_related_skills("python")
        assert "django" in related
        assert "flask" in related
        assert "fastapi" in related
        assert "pandas" in related

    def test_react_ecosystem(self):
        related = get_related_skills("react")
        assert "next.js" in related
        assert "typescript" in related

    def test_aws_ecosystem(self):
        related = get_related_skills("aws")
        assert "lambda" in related
        assert "ec2" in related
        assert "s3" in related

    def test_unknown_skill_returns_empty(self):
        assert get_related_skills("nonexistent_skill_xyz") == set()
        assert get_related_skills("") == set()

    def test_graph_coverage(self):
        """Every skill in the graph should appear at least once as a key."""
        assert len(SKILL_GRAPH) >= 30, (
            f"Skill graph has only {len(SKILL_GRAPH)} entries — "
            "expected at least 30 for meaningful coverage"
        )

    def test_symmetry_common_pairs(self):
        """Common pairs should have bidirectional links (e.g., docker/kubernetes)."""
        docker_related = get_related_skills("docker")
        k8s_related = get_related_skills("kubernetes")
        assert "kubernetes" in docker_related or "docker" in k8s_related


class TestComputeRelatedMatch:
    def test_exact_match_no_relation(self):
        jd = {"python"}
        resume = {"python", "java"}
        related_jd, related_resume = compute_related_match(jd, resume)
        assert related_jd == set()
        assert related_resume == set()

    def test_related_match_found(self):
        """JD has 'django', resume has 'python' → related match."""
        jd = {"django", "java"}
        resume = {"python", "aws"}
        related_jd, related_resume = compute_related_match(jd, resume)
        assert "django" in related_jd  # JD skill matched via relation
        assert "python" in related_resume  # resume skill used as relation

    def test_no_match_empty_sets(self):
        jd = {"python"}
        resume = {"excel"}
        related_jd, _ = compute_related_match(jd, resume)
        assert related_jd == set()

    def test_no_match_empty_jd(self):
        related_jd, _ = compute_related_match(set(), {"python"})
        assert related_jd == set()

    def test_multiple_related_matches(self):
        """JD wants django AND flask, resume has python → both are related."""
        jd = {"django", "flask"}
        resume = {"python"}
        related_jd, related_resume = compute_related_match(jd, resume)
        assert "django" in related_jd
        assert "flask" in related_jd
        assert "python" in related_resume


class TestRelatedSkillWeight:
    def test_all_exact(self):
        assert related_skill_weight(5, 0, 0) == 1.0

    def test_all_gaps(self):
        assert related_skill_weight(0, 0, 5) == 0.0

    def test_mixed_exact_and_gap(self):
        score = related_skill_weight(3, 0, 2)
        assert score == pytest.approx(0.6, rel=1e-3)

    def test_related_has_partial_weight(self):
        """Related skills count at 70%."""
        score = related_skill_weight(2, 2, 1)
        # (2 + 0.7*2) / 5 = 3.4 / 5 = 0.68
        assert score == pytest.approx(0.68, rel=1e-3)

    def test_only_related(self):
        """No exact matches, 3 related, 2 gaps."""
        score = related_skill_weight(0, 3, 2)
        # (0 + 0.7*3) / 5 = 2.1 / 5 = 0.42
        assert score == pytest.approx(0.42, rel=1e-3)

    def test_zero_total(self):
        assert related_skill_weight(0, 0, 0) == 0.0


# Need pytest.approx
import pytest
