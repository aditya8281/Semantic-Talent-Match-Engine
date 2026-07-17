"""Tests for skill matcher with graph-based matching."""

from app.analysis.skill_matcher import SkillMatcher, SuggestionGenerator


class TestSkillMatcherWithGraph:
    def test_match_returns_4_values(self):
        matched, gaps, extras, related = SkillMatcher.match(
            "I know Python and React",
            "We need Python, Django, and Kubernetes",
        )
        assert isinstance(matched, list)
        assert isinstance(gaps, list)
        assert isinstance(extras, list)
        assert isinstance(related, list) or related is None

    def test_exact_match(self):
        matched, gaps, extras, related = SkillMatcher.match(
            "Skilled in Python, SQL, and Docker",
            "Need Python, SQL, Docker, Kubernetes",
        )
        assert "python" in matched
        assert "sql" in matched
        assert "docker" in matched
        assert "kubernetes" in gaps

    def test_related_match_django_python(self):
        """JD wants Django, resume has Python → related match."""
        matched, gaps, extras, related = SkillMatcher.match(
            "Expert in Python and React",
            "Need Django, React, and Kubernetes",
        )
        assert "react" in matched  # exact
        assert "django" in related  # related via Python
        assert "kubernetes" in gaps  # no relation

    def test_related_match_pytorch_tensorflow(self):
        matched, gaps, extras, related = SkillMatcher.match(
            "Experience with PyTorch",
            "Need TensorFlow and Python",
        )
        assert "pytorch" in extras  # in resume, not in JD
        assert "tensorflow" in related or "tensorflow" in gaps

    def test_no_exact_no_gaps_are_gaps(self):
        """Skills completely unrelated → all remain as gaps."""
        matched, gaps, extras, related = SkillMatcher.match(
            "Proficient in Excel and Word",
            "Need Kubernetes and Terraform",
        )
        assert len(matched) == 0
        assert "kubernetes" in gaps
        assert "terraform" in gaps

    def test_extras_are_skills_not_in_jd(self):
        matched, gaps, extras, related = SkillMatcher.match(
            "Python, Rust, and OCaml",
            "Need Python and TypeScript",
        )
        assert "rust" in extras

    def test_match_basic_legacy_returns_3(self):
        result = SkillMatcher.match_basic(
            "Python and React",
            "Python, Django, and Vue",
        )
        assert len(result) == 3


class TestSkillMatchRatio:
    def test_exact_only(self):
        ratio = SkillMatcher.skill_match_ratio(["Python", "SQL"], ["Kubernetes"], None)
        assert ratio == 2.0 / 3.0

    def test_with_related(self):
        """related skills get partial credit."""
        ratio = SkillMatcher.skill_match_ratio(
            ["Python"], ["Kubernetes"], ["Django"]
        )
        # (1 + 0.7*1) / (1 + 1 + 1) = 1.7 / 3
        assert ratio == pytest.approx(0.5667, rel=1e-3)

    def test_all_empty(self):
        assert SkillMatcher.skill_match_ratio([], [], []) == 0.0

    def test_all_matched(self):
        assert SkillMatcher.skill_match_ratio(["a", "b"], [], None) == 1.0

    def test_all_related(self):
        """No exact, 2 related, 1 gap → 0.7*2/3."""
        ratio = SkillMatcher.skill_match_ratio([], ["gap"], ["rel1", "rel2"])
        assert ratio == pytest.approx(0.4667, rel=1e-3)

    def test_legacy_no_related_uses_exact(self):
        assert SkillMatcher.skill_match_ratio(["a", "b"], ["c", "d"]) == 0.5


class TestSuggestionGenerator:
    def test_basic_suggestions(self):
        suggestions = SuggestionGenerator.generate(
            ["Python"], ["Kubernetes"], ["Rust"], 0.45,
        )
        assert len(suggestions) >= 2

    def test_with_related(self):
        suggestions = SuggestionGenerator.generate(
            ["Python"], ["Kubernetes"], ["Rust"], 0.45,
            related_skills=["Django"],
        )
        related_found = any("related" in s.lower() for s in suggestions)
        assert related_found, "Expected a related-skill suggestion"

    def test_with_experience_years(self):
        suggestions = SuggestionGenerator.generate(
            ["Python"], ["Kubernetes"], [], 0.45,
            experience_years=7.0,
        )
        exp_found = any("7" in s for s in suggestions)
        assert exp_found, "Expected experience-based suggestion"

    def test_experience_years_rounding(self):
        suggestions = SuggestionGenerator.generate(
            ["Python"], ["Kubernetes"], [], 0.55,
            experience_years=0.5,
        )
        exp_found = any("year" in s.lower() for s in suggestions)
        assert exp_found

    def test_high_score_suggestion(self):
        suggestions = SuggestionGenerator.generate(
            ["Python", "SQL", "Docker"], [], [], 0.85,
        )
        strong = any("Strong" in s for s in suggestions)
        assert strong

    def test_low_score_suggestion(self):
        suggestions = SuggestionGenerator.generate(
            [], ["Python", "SQL"], [], 0.25,
        )
        limited = any("Limited" in s for s in suggestions)
        assert limited


import pytest
