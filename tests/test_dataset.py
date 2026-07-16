import logging

from app.data.dataset import JD_TEMPLATES, DEFAULT_CATEGORIES, generate_job_descriptions


def test_generate_all_categories():
    """Generate JD for every default category."""
    result = generate_job_descriptions()
    assert len(result) == len(DEFAULT_CATEGORIES)

    categories = {entry["category"] for entry in result}
    assert categories == set(DEFAULT_CATEGORIES)


def test_generate_subset():
    """Generate JD for specific categories only."""
    cats = ["DATA SCIENCE", "WEB DEVELOPER"]
    result = generate_job_descriptions(cats)
    assert len(result) == 2
    assert result[0]["category"] == "DATA SCIENCE"
    assert result[1]["category"] == "WEB DEVELOPER"
    assert result[0]["text"] == JD_TEMPLATES["DATA SCIENCE"]
    assert "id" in result[0]


def test_generate_ids_are_sequential():
    """IDs follow jd_000, jd_001, ... pattern."""
    result = generate_job_descriptions(["DATA SCIENCE", "DEVOPS ENGINEER"])
    assert result[0]["id"] == "jd_000"
    assert result[1]["id"] == "jd_001"


def test_generate_skips_unknown_category():
    """Unknown categories are skipped with a warning."""
    result = generate_job_descriptions(["DATA SCIENCE", "FAKE_CATEGORY", "WEB DEVELOPER"])
    assert len(result) == 2
    assert result[0]["category"] == "DATA SCIENCE"
    assert result[1]["category"] == "WEB DEVELOPER"


def test_generate_empty_list():
    """Empty category list returns empty result."""
    assert generate_job_descriptions([]) == []


def test_jd_templates_all_have_text():
    """Every template is a non-empty string."""
    for cat, template in JD_TEMPLATES.items():
        assert template, f"Empty template for {cat}"
        assert len(template) > 50, f"Template too short for {cat}"


def test_default_categories_sorted():
    """DEFAULT_CATEGORIES are sorted alphabetically."""
    assert DEFAULT_CATEGORIES == sorted(JD_TEMPLATES.keys())
