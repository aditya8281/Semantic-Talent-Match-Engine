"""Tests for resume chunker — section-level chunking and score aggregation."""

from app.embedding.chunker import chunk_resume, aggregate_section_scores


RESUME_WITH_SECTIONS = """Software engineer with 5 years of full-stack development.

Experience
Led development of microservices architecture at Tech Corp.
Designed and implemented REST APIs using Python and FastAPI.

Skills
Python, JavaScript, React, PostgreSQL, Docker, AWS, Git, CI/CD.

Education
MS in Computer Science, Stanford University.

Certifications
AWS Solutions Architect, Kubernetes Admin (CKA).

Projects
Built a real-time chat application using WebSockets and React.
"""

RESUME_TEXT_ONLY = "Just a short resume text with no clear sections."


class TestChunkResume:
    def test_chunks_created_for_known_sections(self):
        chunks = chunk_resume("res_001", RESUME_WITH_SECTIONS)
        section_names = {c["section"] for c in chunks}
        assert "experience" in section_names
        assert "skills" in section_names
        assert "education" in section_names
        assert "certifications" in section_names
        assert "projects" in section_names

    def test_all_chunks_have_required_fields(self):
        chunks = chunk_resume("res_001", RESUME_WITH_SECTIONS)
        for c in chunks:
            assert "resume_id" in c
            assert c["resume_id"] == "res_001"
            assert "section" in c
            assert "text" in c
            assert len(c["text"]) >= 10
            assert "weight" in c
            assert 0.0 < c["weight"] <= 1.0

    def test_summary_not_indexed(self):
        """Summary section is not in INDEXED_SECTIONS."""
        chunks = chunk_resume("res_001", RESUME_WITH_SECTIONS)
        for c in chunks:
            assert c["section"] != "summary"

    def test_short_text_fallback(self):
        chunks = chunk_resume("res_002", "hi")
        # len < 10 → should produce no chunks
        assert len(chunks) == 0

    def test_fallback_full_chunk(self):
        """When no indexed sections found, create 'full' chunk."""
        chunks = chunk_resume("res_003", "A" * 20)  # no section headers, but ≥10 chars
        assert len(chunks) >= 1
        assert chunks[0]["section"] == "full"
        assert chunks[0]["weight"] == 1.0

    def test_skills_chunk_contains_skills(self):
        chunks = chunk_resume("res_004", RESUME_WITH_SECTIONS)
        skills_chunks = [c for c in chunks if c["section"] == "skills"]
        if skills_chunks:
            assert "python" in skills_chunks[0]["text"].lower()


class TestAggregateSectionScores:
    def test_aggregation_basic(self):
        chunk_scores = [
            ("res_001", "experience", 0.9),
            ("res_001", "skills", 0.8),
            ("res_001", "education", 0.6),
            ("res_002", "experience", 0.7),
        ]
        results = aggregate_section_scores(chunk_scores, top_k=10)
        assert len(results) == 2
        assert results[0]["resume_id"] == "res_001"
        assert results[1]["resume_id"] == "res_002"

    def test_aggregation_weighted(self):
        """Experience should contribute more than education."""
        chunk_scores = [
            ("res_a", "experience", 1.0),
            ("res_b", "education", 1.0),
        ]
        results = aggregate_section_scores(chunk_scores, top_k=10)
        # res_a has experience (weight 0.40) → 0.40
        # res_b has education (weight 0.10) → 0.10
        res_a = [r for r in results if r["resume_id"] == "res_a"][0]
        res_b = [r for r in results if r["resume_id"] == "res_b"][0]
        assert res_a["score"] > res_b["score"]

    def test_top_k_respected(self):
        chunk_scores = [
            (f"res_{i:03d}", "experience", 0.5) for i in range(20)
        ]
        results = aggregate_section_scores(chunk_scores, top_k=5)
        assert len(results) == 5

    def test_top_section_detected(self):
        chunk_scores = [
            ("res_001", "experience", 0.9),
            ("res_001", "skills", 0.7),
            ("res_001", "education", 0.3),
        ]
        results = aggregate_section_scores(chunk_scores, top_k=10)
        assert results[0]["top_section"] == "experience"
        assert "section_scores" in results[0]

    def test_empty_input(self):
        assert aggregate_section_scores([]) == []
