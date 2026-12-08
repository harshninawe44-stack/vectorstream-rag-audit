# Evaluation methodology

## Research question

How reliably does a retrieval-augmented generation (RAG) pipeline retrieve useful evidence and produce answers whose factual claims are supported by that evidence?

## Suggested experiment design

Use a small, human-reviewed corpus and a held-out question set. Each case should contain:

- a question;
- one expected answer or reference fact;
- the relevant document(s) or passage(s);
- an optional candidate answer from a baseline model;
- human labels for claim support: `supported`, `unsupported`, `contradicted`, or `insufficient evidence`.

Change one factor at a time:

1. **Embedding model:** local deterministic hashing vs Gemini Embedding.
2. **Chunk size:** for example, 400, 700, and 1,000 characters.
3. **Overlap:** for example, 0%, 10%, and 20% of chunk size.
4. **Top-k:** 1, 3, 5, and 8 retrieved passages.
5. **Answer method:** extractive evidence preview vs Gemini grounded generation.
6. **Judge:** lexical overlap vs Gemini LLM-as-judge vs human labels.

## Metrics to report

- **Retrieval hit rate:** proportion of questions that retrieve at least one labelled relevant passage.
- **Context relevance:** relevance of retrieved passages to the expected answer. The current app's term-coverage metric is only a proxy.
- **Groundedness:** fraction of answer claims supported by retrieved evidence. Score claim-by-claim against the human labels for the gold benchmark.
- **Unsupported-claim precision:** of claims flagged unsupported by the system, how many are actually unsupported according to human labels?
- **Unsupported-claim recall:** of all human-labelled unsupported claims, how many did the system flag?
- **Contradiction detection:** precision and recall for claims that conflict with evidence.
- **Latency:** wall-clock time from query submission to answer/audit response.
- **API usage/cost:** record embedding, generation and judge calls separately.

## Reporting rules

1. Keep development and test questions separate.
2. Do not tune prompts or thresholds against the final test set.
3. Report sample size and confidence intervals where possible.
4. Preserve model IDs, prompt versions, corpus snapshot, chunk settings and top-k for reproducibility.
5. Never call a lexical overlap score or uncalibrated LLM-judge score a proven hallucination probability.
