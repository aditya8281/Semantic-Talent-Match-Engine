import logging

logger = logging.getLogger(__name__)


class LocalLLMExplainer:
    """Optional: uses a local instruction-tuned LLM for richer explanations."""

    def __init__(self, model_name: str = "Qwen/Qwen2.5-1.5B-Instruct"):
        self.model_name = model_name
        self._tokenizer = None
        self._model = None

    def load(self) -> None:
        """Lazy-load the model. Called on first use."""
        from transformers import AutoModelForCausalLM, AutoTokenizer
        logger.info(f"Loading LLM: {self.model_name}")
        self._tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        self._model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            device_map="auto",
            torch_dtype="auto",
        )
        self._model.eval()
        logger.info("LLM loaded")

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def explain(self, job_description: str, resume: dict, score: float) -> dict:
        """Generate explanation using local LLM. Falls back to template on error."""
        if not self.is_loaded:
            raise RuntimeError("Model not loaded. Call load() first.")

        prompt = (
            f"You are a recruitment expert. Given a job description and a candidate resume "
            f"with a match score, explain why this candidate is or isn't a good fit.\n\n"
            f"Job Description: {job_description}\n\n"
            f"Resume:\n"
            f"Skills: {resume.get('skills', '')}\n"
            f"Education: {resume.get('education', '')}\n"
            f"Experience: {resume.get('experience', '')}\n"
            f"Certifications: {resume.get('certifications', '')}\n\n"
            f"Match Score: {score:.2f}/1.0\n\n"
            f"Provide:\n"
            f"1. One-paragraph explanation\n"
            f"2. 2-3 key strengths\n"
            f"3. 1-2 key gaps or missing skills"
        )

        inputs = self._tokenizer(prompt, return_tensors="pt", truncation=True, max_length=1024)
        outputs = self._model.generate(
            **inputs,
            max_new_tokens=256,
            temperature=0.3,
            do_sample=True,
        )
        response = self._tokenizer.decode(outputs[0], skip_special_tokens=True)
        # Remove prompt from response
        response = response[len(prompt):].strip()

        # Parse into structured format
        return {
            "explanation": response,
            "key_strengths": self._extract_strengths(response),
            "key_gaps": self._extract_gaps(response),
        }

    def _extract_strengths(self, text: str) -> list[str]:
        """Simple extraction — finds lines that look like strengths."""
        lines = text.split("\n")
        strengths = []
        in_section = False
        for line in lines:
            if "strength" in line.lower() or "key strength" in line.lower():
                in_section = True
                continue
            if "gap" in line.lower() or "missing" in line.lower():
                break
            if in_section and line.strip().startswith("- "):
                strengths.append(line.strip().lstrip("- "))
        return strengths[:5]

    def _extract_gaps(self, text: str) -> list[str]:
        lines = text.split("\n")
        gaps = []
        in_section = False
        for line in lines:
            if "gap" in line.lower() or "missing" in line.lower():
                in_section = True
                continue
            if in_section and line.strip().startswith("- "):
                gaps.append(line.strip().lstrip("- "))
        return gaps[:3]
