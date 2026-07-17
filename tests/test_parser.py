"""Tests for structured resume parser."""

from app.analysis.parser import ResumeParser


class TestSectionSplitting:
    def test_no_headers(self):
        """Plain text with no recognized headers → all goes to summary."""
        text = "Experienced software engineer with 5 years in Python.\nBuilt web apps and APIs."
        parsed = ResumeParser.parse(text)
        assert "summary" in parsed["sections"]
        assert parsed["sections"]["summary"] == text

    def test_single_section(self):
        text = "Professional Summary\nExperienced engineer with Python skills."
        parsed = ResumeParser.parse(text)
        assert "summary" in parsed["sections"]
        assert "Python" in parsed["sections"]["summary"]

    def test_multiple_sections(self):
        text = (
            "Professional Summary\nExperienced engineer.\n\n"
            "Experience\nSenior dev at Acme 2020-2023.\n\n"
            "Education\nMS in Computer Science, 2019.\n"
        )
        parsed = ResumeParser.parse(text)
        sections = parsed["sections"]
        assert "summary" in sections
        assert "experience" in sections
        assert "education" in sections
        assert "Experienced" in sections["summary"]
        assert "Senior dev" in sections["experience"]
        assert "Computer Science" in sections["education"]

    def test_skills_section(self):
        text = (
            "Technical Skills\nPython, Java, React, Docker.\n\n"
            "Experience\nDeveloper at Corp 2020-present.\n"
        )
        parsed = ResumeParser.parse(text)
        sections = parsed["sections"]
        assert "skills" in sections
        assert "Python, Java" in sections["skills"]
        assert "experience" in sections

    def test_empty_text(self):
        parsed = ResumeParser.parse("")
        assert parsed["sections"] == {}
        assert parsed["experience_years"] is None
        assert parsed["education_level"] is None

    def test_whitespace_only(self):
        parsed = ResumeParser.parse("   \n  \n  ")
        assert parsed["sections"] == {}


class TestExperienceExtraction:
    def test_date_range_years(self):
        text = "Senior Engineer at Acme 2020-2023"
        years = ResumeParser._extract_experience_years(text)
        assert years == 3.0

    def test_date_range_with_months(self):
        text = "Engineer at Corp Jan 2020 - Dec 2023"
        years = ResumeParser._extract_experience_years(text)
        assert years == 3.0

    def test_present_ongoing(self):
        text = "Lead at Startup 2022 - Present"
        years = ResumeParser._extract_experience_years(text)
        assert years is not None
        assert years >= 4.0  # 2026 - 2022 = 4
        assert years <= 5.0

    def test_multiple_roles(self):
        text = (
            "Junior at Co 2018-2020\n"
            "Senior at Co 2020-2023\n"
        )
        years = ResumeParser._extract_experience_years(text)
        # 2 + 3 = 5
        assert years == 5.0

    def test_no_dates(self):
        text = "Built many applications using various technologies."
        years = ResumeParser._extract_experience_years(text)
        assert years is None

    def test_empty_experience(self):
        years = ResumeParser._extract_experience_years("")
        assert years is None

    def test_current_year_only(self):
        """If all dates are in the same year, default to 0.5."""
        text = "Intern at Co 2026 - Present"
        years = ResumeParser._extract_experience_years(text)
        assert years == 0.5

    def test_fractional_year(self):
        text = "Contractor at Acme 2022-2023"
        years = ResumeParser._extract_experience_years(text)
        assert years == 1.0

    def test_emo_dash(self):
        text = "Role at Co 2020–2023"
        years = ResumeParser._extract_experience_years(text)
        assert years == 3.0


class TestEducationExtraction:
    def test_bachelors(self):
        level, field = ResumeParser._extract_education("BS in Computer Science, 2019")
        assert level == "bachelors"
        assert field is not None

    def test_masters(self):
        level, field = ResumeParser._extract_education("MS in Data Science, 2021")
        assert level == "masters"

    def test_phd(self):
        level, field = ResumeParser._extract_education("PhD in Computer Engineering")
        assert level == "phd"

    def test_mba(self):
        level, field = ResumeParser._extract_education("MBA, Harvard 2020")
        assert level == "masters"

    def test_no_education(self):
        level, field = ResumeParser._extract_education("")
        assert level is None
        assert field is None

    def test_unparseable_text(self):
        level, field = ResumeParser._extract_education("Some random text about learning")
        assert level is None  # might match "associate" or "diploma" or nothing
        # This is fine — we don't want false positives


class TestFullParse:
    def test_complete_resume(self):
        text = (
            "Senior Software Engineer\n"
            "Experienced full-stack engineer with 7 years of experience.\n\n"
            "Experience\n"
            "Engineering Lead at BigCo 2020-2025\n"
            "Led team of 5 building microservices.\n"
            "Senior Engineer at Startup 2018-2020\n"
            "Built React frontend and Python backend.\n\n"
            "Education\n"
            "MS in Computer Science, Stanford 2017\n\n"
            "Technical Skills\n"
            "Python, React, TypeScript, Docker, Kubernetes\n"
        )
        parsed = ResumeParser.parse(text)
        assert parsed["experience_years"] == 7.0  # 2020-2025=5 + 2018-2020=2
        assert parsed["education_level"] == "masters"
        assert parsed["has_degree"] is True
        assert "summary" in parsed["sections"]
        assert "experience" in parsed["sections"]
        assert "education" in parsed["sections"]
        assert "skills" in parsed["sections"]
