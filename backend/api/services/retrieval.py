"""Tenant-scoped pgvector similarity retrieval."""
from pgvector.django import CosineDistance
from api.models import Chunk
from .gemini import embed_texts


def retrieve_chunks(tenant_id, knowledge_base, query: str, top_k: int = 5) -> list[dict]:
    vector = embed_texts(
        [query], knowledge_base.embedding_provider,
        task_type="RETRIEVAL_QUERY", model_name=knowledge_base.embedding_model,
    )[0]
    rows = (
        Chunk.objects
        .filter(tenant_id=tenant_id, knowledge_base_id=knowledge_base.id, document__tenant_id=tenant_id)
        .select_related("document")
        .annotate(distance=CosineDistance("embedding", vector))
        .order_by("distance")[:top_k]
    )
    results = []
    for index, chunk in enumerate(rows, start=1):
        distance = float(chunk.distance)
        results.append({
            "document_id": str(chunk.document_id),
            "filename": chunk.document.filename,
            "chunk_index": chunk.chunk_index,
            "content": chunk.content,
            "similarity": round(max(0.0, min(1.0, 1.0 - distance)), 4),
            "source_id": f"S{index}",
        })
    return results
