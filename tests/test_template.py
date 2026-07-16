from app.explanation.template import TemplateExplainer


def test_explain_high_score():
    explainer = TemplateExplainer()
    resume = {
        "category": "DATA SCIENCE",
        "cleaned_text": "python machine learning statistics pandas sql deep learning",
        "skills": "python, tensorflow, nlp",
    }
    result = explainer.explain(
        job_description="Seeking a data scientist...",
        resume=resume,
        score=0.85,
    )
    assert "strong" in result["explanation"].lower()
    assert len(result["key_strengths"]) > 0


def test_explain_medium_score():
    explainer = TemplateExplainer()
    resume = {
        "category": "DATA SCIENCE",
        "cleaned_text": "python some experience",
        "skills": "python, sql",
    }
    result = explainer.explain(
        job_description="Looking for data scientist",
        resume=resume,
        score=0.6,
    )
    assert "relevant" in result["explanation"].lower()
    assert "gaps" in result["explanation"].lower()


def test_explain_low_score():
    explainer = TemplateExplainer()
    resume = {
        "category": "DATA SCIENCE",
        "cleaned_text": "javascript html css",
        "skills": "",
    }
    result = explainer.explain(
        job_description="Data science role",
        resume=resume,
        score=0.3,
    )
    assert "limited" in result["explanation"].lower()


def test_explain_unknown_category():
    explainer = TemplateExplainer()
    resume = {
        "category": "NONEXISTENT",
        "cleaned_text": "python java sql",
        "skills": "",
    }
    # Falls back to SOFTWARE ENGINEER keywords
    result = explainer.explain("desc", resume, 0.7)
    assert len(result["key_strengths"]) > 0


def test_explain_returns_key_strengths_and_gaps():
    explainer = TemplateExplainer()
    resume = {
        "category": "WEB DEVELOPER",
        "cleaned_text": "javascript html css react",
        "skills": "typescript",
    }
    result = explainer.explain("web dev role", resume, 0.9)
    assert "key_strengths" in result
    assert "key_gaps" in result
    # Should have found javascript, react, html, css, typescript
    assert len(result["key_strengths"]) >= 3
    # Missing keywords
    assert len(result["key_gaps"]) > 0


def test_explain_empty_resume():
    explainer = TemplateExplainer()
    resume = {"category": "", "cleaned_text": "", "skills": ""}
    result = explainer.explain("some job", resume, 0.5)
    assert isinstance(result["explanation"], str)
    assert len(result["key_strengths"]) == 0
