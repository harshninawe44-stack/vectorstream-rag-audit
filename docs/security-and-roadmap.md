# Security model and engineering roadmap

## Implemented in this project

- Passwords use Django's Argon2 password hasher.
- API access uses signed JWT bearer tokens with expiry, user ID, and tenant ID.
- The tenant claim is verified against the active database user; callers cannot select another tenant in an API payload.
- Tenant-owned reads and writes filter on the authenticated user's tenant ID.
- Knowledge-base access is checked before document, query, and evaluation operations.
- DRF anonymous/user throttling is enabled with conservative development defaults.
- CORS is restricted to configured frontend origins.
- Retrieved document text is treated as untrusted input in the Gemini answer-generation prompt.
- Gemini API keys are read from server-side environment variables and are not sent to the browser.
- Knowledge bases pin their embedding provider/model to prevent invalid vector comparisons.

## Known limitations

This is an academic project MVP, not a production multi-tenant SaaS security certification. Tenant isolation currently relies on application-level queryset filtering. Before public deployment, add PostgreSQL Row-Level Security with a non-owner database role and cross-tenant direct-SQL tests. The React application retains the original `localStorage` bearer-token session behaviour; this is exposed to token theft if an XSS vulnerability is introduced.

## Production hardening checklist

1. Add PostgreSQL RLS policies for every tenant-owned table; set tenant context transaction-locally and use an application DB role that cannot bypass RLS.
2. Add composite tenant-aware foreign keys so a child row cannot point at a parent row from another tenant.
3. Move access tokens to Secure, HttpOnly, SameSite cookies with CSRF protection; add refresh-token rotation, logout revocation, password reset and email verification.
4. Add membership invitations, RBAC enforcement and administrative audit logs.
5. Add file upload validation, MIME allowlists, malware scanning, async ingestion workers, retry state, document versioning and deletion propagation.
6. Add hybrid BM25 + dense retrieval, metadata filters, reranking and retrieval thresholds.
7. Build a human-labelled groundedness benchmark with supported, unsupported, partially supported and contradictory claims. Measure precision, recall, calibration and inter-annotator agreement before publishing a hallucination-detection rate.
8. Record model and prompt versions, token usage, request latency, estimated cost and evaluator configuration per run.
9. Add secrets management, structured logs, traces, metrics, database backups and restore tests.

## Suggested final-year project extension work

- Build a curated evaluation dataset from a public domain such as electronics documentation or university notes.
- Compare local feature-hashing retrieval with Gemini embeddings on the same question set.
- Compare extractive answers with Gemini-generated answers.
- Compare lexical overlap scoring with the Gemini LLM judge against a small human-labelled gold set.
- Report retrieval hit rate, context relevance, answer groundedness, unsupported-claim precision/recall, response latency and approximate API cost.
- Include an ablation study for chunk size, overlap and top-k retrieval.
