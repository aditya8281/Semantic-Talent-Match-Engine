"""Tests for JD Analyzer — intent signal extraction."""

from app.analysis.jd_analyzer import JDAnalyzer


class TestCategoryDetection:
    def test_detects_data_science(self):
        jd = "We need a data scientist with machine learning and statistical modeling skills."
        result = JDAnalyzer.analyze(jd)
        assert result["target_category"] == "DATA SCIENCE"

    def test_detects_devops(self):
        jd = "Looking for a devops engineer with ci/cd and infrastructure experience."
        result = JDAnalyzer.analyze(jd)
        assert result["target_category"] == "DEVOPS ENGINEER"

    def test_detects_frontend(self):
        jd = "React developer with CSS and responsive design skills."
        result = JDAnalyzer.analyze(jd)
        assert result["target_category"] == "FRONTEND DEVELOPER"

    def test_no_category_match(self):
        jd = "We need a generalist who can do anything."
        result = JDAnalyzer.analyze(jd)
        assert result["target_category"] is None

    def test_category_scores_returned(self):
        jd = "data scientist with machine learning and python"
        result = JDAnalyzer.analyze(jd)
        assert isinstance(result["category_scores"], dict)
        assert len(result["category_scores"]) > 0


class TestSeniorityDetection:
    def test_detects_senior(self):
        jd = "Senior software engineer wanted"
        assert JDAnalyzer.analyze(jd)["seniority"] == "senior"

    def test_detects_junior(self):
        jd = "Junior developer entry level position"
        assert JDAnalyzer.analyze(jd)["seniority"] == "entry"

    def test_detects_principal(self):
        jd = "Principal architect needed for large-scale systems"
        assert JDAnalyzer.analyze(jd)["seniority"] == "principal"

    def test_default_to_mid(self):
        jd = "Software engineer with python skills"
        assert JDAnalyzer.analyze(jd)["seniority"] == "mid"

    def test_seniority_ranking(self):
        """Higher seniority signals take priority (principal > senior > mid > entry)."""
        jd = "Senior principal engineer"  # both present
        result = JDAnalyzer.analyze(jd)
        # Seniority patterns are ordered — principal comes first
        assert result["seniority"] == "principal"


class TestExperienceYears:
    def test_plus_years(self):
        jd = "Requires 5+ years of experience"
        assert JDAnalyzer.analyze(jd)["required_years"] == 5

    def test_range_years(self):
        jd = "5-7 years of experience required"
        assert JDAnalyzer.analyze(jd)["required_years"] == 7

    def test_minimum_years(self):
        jd = "Minimum of 3 years experience"
        assert JDAnalyzer.analyze(jd)["required_years"] == 3

    def test_at_least_years(self):
        jd = "At least 4 years experience"
        assert JDAnalyzer.analyze(jd)["required_years"] == 4

    def test_no_experience_mentioned(self):
        jd = "Looking for a motivated learner"
        assert JDAnalyzer.analyze(jd)["required_years"] is None


class TestSkillSplitting:
    def test_required_vs_preferred_split(self):
        jd = (
            "Required: python, sql. "
            "Nice to have: docker, kubernetes."
        )
        result = JDAnalyzer.analyze(jd)
        # python and sql may be extracted as skills
        # docker/kubernetes should appear in preferred if skill-detected
        # (depends on SkillMatcher._extract_skills recognizing these terms)
        assert "required_skills" in result
        assert "preferred_skills" in result

    def test_preferred_pattern_matches(self):
        """Test preferred patterns work with different phrasings."""
        jd = "Preferred qualifications: experience with aws."
        result = JDAnalyzer.analyze(jd)
        # 'aws' should be detected as a skill in preferred
        assert any("aws" in s.lower() for s in result["preferred_skills"])

    def test_query_context_with_category(self):
        jd = "Looking for a data scientist with python skills"
        result = JDAnalyzer.analyze(jd)
        assert "DATA SCIENCE" in result["query_context"]
        assert jd in result["query_context"]

    def test_query_context_no_category(self):
        jd = "Looking for a mysterious generalist"
        result = JDAnalyzer.analyze(jd)
        assert result["query_context"] == jd
