"""Pure service tests; no database or live Gemini key is required."""
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from api.services.auditor import lexical_audit, lexical_relevance
from api.services.gemini import _hash_embedding
from api.services.chunking import split_text


def test_chunking_covers_document_and_respects_overlap():
    text = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu"
    chunks = split_text(text, chunk_size=24, overlap=5)
    assert len(chunks) > 1
    assert chunks[0]
    assert chunks[-1].split()[-1] == "mu"
    assert all(len(chunk) <= 24 for chunk in chunks)


def test_chunking_rejects_invalid_overlap():
    try:
        split_text("abc", chunk_size=10, overlap=10)
    except ValueError as exc:
        assert "chunk_size > overlap" in str(exc)
    else:
        raise AssertionError("Expected invalid overlap to raise ValueError")


def test_hash_embedding_is_normalized_and_deterministic():
    first = _hash_embedding("VectorStream retrieval quality", 768)
    second = _hash_embedding("VectorStream retrieval quality", 768)
    assert first == second
    assert len(first) == 768
    assert abs(sum(value * value for value in first) ** 0.5 - 1.0) < 1e-8


def test_lexical_audit_marks_unsupported_terms():
    result = lexical_audit("PostgreSQL uses a quantum blockchain", "PostgreSQL stores vector embeddings")
    assert "quantum" in result["unsupported_terms"]
    assert result["answer_groundedness"] < 1
    assert result["scoring_method"] == "lexical_overlap_heuristic"


def test_lexical_relevance_is_bounded():
    score = lexical_relevance("vector search with pgvector", "pgvector supports vector search")
    assert 0 <= score <= 1
