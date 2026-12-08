"""Answer support metrics. The lexical method is explicitly heuristic."""
import re

STOP_WORDS = {
    "about", "after", "again", "also", "among", "because", "been", "being", "between",
    "could", "does", "doing", "during", "each", "from", "have", "into", "just", "more",
    "most", "only", "other", "over", "same", "some", "such", "than", "that", "their",
    "there", "these", "they", "this", "those", "through", "under", "very", "what", "when",
    "where", "which", "while", "with", "would", "your", "will", "shall", "should", "must",
    "were", "them", "then", "here", "ours", "ourselves", "yourself", "themselves", "herself",
    "himself", "itself", "once", "upon", "doesn", "isn", "aren", "wasn", "weren", "hasn",
    "hadn", "don", "didn", "can", "cannot", "the", "and", "for", "are", "but", "not", "you",
    "all", "any", "out", "who", "how", "why", "its", "our", "his", "her", "she", "him",
    "they", "them", "was", "were", "has", "had", "get", "got", "use", "used", "using",
}


def content_terms(text: str) -> set[str]:
    words = re.findall(r"[a-zA-Z][a-zA-Z0-9_-]{2,}", text.lower())
    return {word for word in words if word not in STOP_WORDS}


def lexical_audit(answer: str, evidence: str) -> dict:
    answer_terms = content_terms(answer)
    evidence_terms = content_terms(evidence)
    if not answer_terms:
        groundedness = 1.0 if not answer.strip() else 0.0
    else:
        groundedness = len(answer_terms & evidence_terms) / len(answer_terms)
    groundedness = round(max(0.0, min(1.0, groundedness)), 4)
    unsupported = sorted(answer_terms - evidence_terms)[:30]
    risk = round(1.0 - groundedness, 4)
    level = "low" if risk <= 0.15 else "medium" if risk <= 0.40 else "high"
    return {
        "answer_groundedness": groundedness,
        "hallucination_risk": risk,
        "unsupported_terms": unsupported,
        "risk_level": level,
        "scoring_method": "lexical_overlap_heuristic",
        "judge_reasoning": "Lexical overlap is a screening heuristic, not semantic entailment or proof of factuality.",
        "unsupported_claims": [],
        "contradictions": [],
    }


def lexical_relevance(expected_answer: str, evidence: str) -> float:
    expected = content_terms(expected_answer)
    if not expected:
        return 0.0
    observed = content_terms(evidence)
    return round(len(expected & observed) / len(expected), 4)
