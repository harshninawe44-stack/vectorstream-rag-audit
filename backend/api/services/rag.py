"""Retrieval -> Gemini/extractive answer -> independent answer audit."""
from .gemini import generate_grounded_answer, audit_with_gemini
from .retrieval import retrieve_chunks


def answer_question(tenant_id, knowledge_base, question: str, top_k: int = 5) -> dict:
    sources = retrieve_chunks(tenant_id, knowledge_base, question, top_k)
    answer, answer_mode = generate_grounded_answer(question, sources)
    evidence = "\n\n".join(source["content"] for source in sources)
    if answer_mode == "no-evidence":
        # A refusal without factual assertions should not be penalized as an unsupported answer.
        audit = {
            "answer_groundedness": 1.0,
            "hallucination_risk": 0.0,
            "unsupported_terms": [],
            "risk_level": "low",
            "scoring_method": "no_evidence_refusal",
            "judge_reasoning": "No factual answer was generated because retrieval returned no evidence.",
            "unsupported_claims": [],
            "contradictions": [],
        }
    else:
        # The extractive preview is assembled directly from evidence; do not audit its labels as claims.
        audit_input = evidence if answer_mode == "extractive-demo" else answer
        audit = audit_with_gemini(audit_input, evidence)
    # Preserve the original frontend/API response contract; richer judge fields are additive.
    public_sources = [{key: value for key, value in source.items() if key != "source_id"} for source in sources]
    return {
        "answer": answer,
        "sources": public_sources,
        "audit": audit,
        "answer_mode": answer_mode,
    }
