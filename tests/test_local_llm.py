from unittest.mock import MagicMock, patch

import pytest


def test_local_llm_not_loaded_by_default():
    """Initial state: model not loaded."""
    from app.explanation.local_llm import LocalLLMExplainer
    llm = LocalLLMExplainer("test-model")
    assert llm.is_loaded is False
    assert llm._model is None


def test_local_llm_raise_on_explain_before_load():
    """explain() raises RuntimeError if load() not called."""
    from app.explanation.local_llm import LocalLLMExplainer
    llm = LocalLLMExplainer()
    with pytest.raises(RuntimeError, match="Model not loaded"):
        llm.explain("job", {"skills": "python"}, 0.5)


@patch("transformers.AutoModelForCausalLM")
@patch("transformers.AutoTokenizer")
def test_local_llm_load(mock_tokenizer_cls, mock_model_cls):
    """load() initializes tokenizer and model."""
    from app.explanation.local_llm import LocalLLMExplainer

    mock_tokenizer = MagicMock()
    mock_model = MagicMock()
    mock_tokenizer_cls.from_pretrained.return_value = mock_tokenizer
    mock_model_cls.from_pretrained.return_value = mock_model

    llm = LocalLLMExplainer("test-model")
    llm.load()

    assert llm.is_loaded is True
    mock_tokenizer_cls.from_pretrained.assert_called_once_with("test-model")
    mock_model_cls.from_pretrained.assert_called_once()
    mock_model.eval.assert_called_once()


@patch("transformers.AutoModelForCausalLM")
@patch("transformers.AutoTokenizer")
def test_local_llm_explain_returns_structure(mock_tokenizer_cls, mock_model_cls):
    """explain() returns dict with explanation, key_strengths, key_gaps."""
    from app.explanation.local_llm import LocalLLMExplainer

    mock_tokenizer = MagicMock()
    mock_model = MagicMock()

    # Build the actual prompt the method constructs
    job_desc = "Looking for data scientist"
    skills = "python, ml"
    prompt = (
        f"You are a recruitment expert. Given a job description and a candidate resume "
        f"with a match score, explain why this candidate is or isn't a good fit.\n\n"
        f"Job Description: {job_desc}\n\n"
        f"Resume:\n"
        f"Skills: {skills}\n"
        f"Education: \n"
        f"Experience: \n"
        f"Certifications: \n\n"
        f"Match Score: {0.80:.2f}/1.0\n\n"
        f"Provide:\n"
        f"1. One-paragraph explanation\n"
        f"2. 2-3 key strengths\n"
        f"3. 1-2 key gaps or missing skills"
    )

    dummy_inputs = {"input_ids": MagicMock(), "attention_mask": MagicMock()}
    mock_tokenizer.return_value = dummy_inputs
    mock_model.generate.return_value = [[101, 102, 103]]
    # Decode returns prompt + response; method slices off the prompt
    mock_tokenizer.decode.return_value = prompt + "\n" + (
        "The candidate has strong data science skills.\n"
        "Key Strengths:\n"
        "- Python expertise\n"
        "- ML experience\n"
        "Key Gaps:\n"
        "- No cloud experience"
    )

    mock_tokenizer_cls.from_pretrained.return_value = mock_tokenizer
    mock_model_cls.from_pretrained.return_value = mock_model

    llm = LocalLLMExplainer("test-model")
    llm.load()

    result = llm.explain(job_desc, {"skills": skills}, 0.8)

    assert "explanation" in result
    assert "key_strengths" in result
    assert "key_gaps" in result
    assert len(result["key_strengths"]) >= 2


def test_local_llm_extract_strengths():
    """_extract_strengths parses bullet points after 'strength' marker."""
    from app.explanation.local_llm import LocalLLMExplainer
    llm = LocalLLMExplainer("test-model")

    strengths = llm._extract_strengths(
        "The candidate is a good fit.\n"
        "Key Strengths:\n"
        "- Python\n"
        "- Machine Learning\n"
        "Gaps:\n"
        "- No SQL"
    )
    assert strengths == ["Python", "Machine Learning"]


def test_local_llm_extract_gaps():
    """_extract_gaps parses bullet points after 'gap' marker."""
    from app.explanation.local_llm import LocalLLMExplainer
    llm = LocalLLMExplainer("test-model")

    gaps = llm._extract_gaps(
        "Key Strengths:\n"
        "- Python\n"
        "Key Gaps:\n"
        "- No SQL\n"
        "- No cloud"
    )
    assert gaps == ["No SQL", "No cloud"]


def test_local_llm_extract_empty_when_no_section():
    """Extraction returns empty lists when no section markers found."""
    from app.explanation.local_llm import LocalLLMExplainer
    llm = LocalLLMExplainer("test-model")
    assert llm._extract_strengths("Just a plain response") == []
    assert llm._extract_gaps("No bullet points here") == []
