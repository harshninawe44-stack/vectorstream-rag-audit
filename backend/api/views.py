"""REST endpoints. Tenant-owned querysets are always scoped to request.user.tenant_id."""
from statistics import mean

from django.contrib.auth.hashers import check_password, make_password
from django.db import transaction
from django.db.models import Count, Q
from django.http import JsonResponse
from django.utils.text import slugify
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AuditRecord, Chunk, Document, EvaluationRun, KnowledgeBase, Tenant, WorkspaceUser
from .serializers import (
    AuditRecordSerializer,
    DocumentIngestSerializer,
    DocumentSerializer,
    EvaluationCreateSerializer,
    EvaluationRunSerializer,
    KnowledgeBaseCreateSerializer,
    KnowledgeBaseSerializer,
    LoginSerializer,
    QuerySerializer,
    RegisterSerializer,
    TenantSerializer,
    UserSerializer,
)
from .services.auditor import lexical_relevance
from .services.chunking import split_text
from .services.gemini import GeminiProviderError, active_embedding_configuration, embed_texts
from .services.rag import answer_question
from .tokens import create_access_token


def health(request):
    return JsonResponse({"status": "ok", "service": "vectorstream-django-api"})


def auth_payload(user):
    return {
        "access_token": create_access_token(user),
        "token_type": "bearer",
        "user": UserSerializer(user).data,
        "tenant": TenantSerializer(user.tenant).data,
    }


def tenant_knowledge_base(user, kb_id):
    """Return only a knowledge base belonging to the authenticated tenant."""
    try:
        return KnowledgeBase.objects.get(id=kb_id, tenant_id=user.tenant_id)
    except KnowledgeBase.DoesNotExist:
        return None


def source_payload(sources):
    return [{key: value for key, value in source.items()} for source in sources]


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        base = slugify(data["organization_name"])[:60] or "workspace"
        slug = base
        suffix = 2
        with transaction.atomic():
            while Tenant.objects.filter(slug=slug).exists():
                slug = f"{base[:70]}-{suffix}"
                suffix += 1
            tenant = Tenant.objects.create(name=data["organization_name"].strip(), slug=slug)
            user = WorkspaceUser.objects.create(
                tenant=tenant,
                email=data["email"].strip().lower(),
                password_hash=make_password(data["password"]),
                full_name=data["full_name"].strip(),
                role="admin",
            )
        return Response(auth_payload(user), status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            tenant = Tenant.objects.get(slug=data["organization_slug"].strip().lower())
            user = WorkspaceUser.objects.select_related("tenant").get(
                tenant=tenant, email=data["email"].strip().lower(), is_active=True
            )
        except (Tenant.DoesNotExist, WorkspaceUser.DoesNotExist):
            return Response({"detail": "Invalid organization, email, or password"}, status=401)
        if not check_password(data["password"], user.password_hash):
            return Response({"detail": "Invalid organization, email, or password"}, status=401)
        return Response(auth_payload(user))


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class DashboardSummaryView(APIView):
    def get(self, request):
        tenant_id = request.user.tenant_id
        return Response({
            "knowledge_bases": KnowledgeBase.objects.filter(tenant_id=tenant_id).count(),
            "documents": Document.objects.filter(tenant_id=tenant_id).count(),
            "evaluation_runs": EvaluationRun.objects.filter(tenant_id=tenant_id).count(),
            "audit_records": AuditRecord.objects.filter(tenant_id=tenant_id).count(),
        })


class KnowledgeBaseListCreateView(APIView):
    def get(self, request):
        rows = KnowledgeBase.objects.filter(tenant_id=request.user.tenant_id).annotate(
            document_count=Count("documents", filter=Q(documents__tenant_id=request.user.tenant_id))
        )
        return Response(KnowledgeBaseSerializer(rows, many=True).data)

    def post(self, request):
        serializer = KnowledgeBaseCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        provider, model_name = active_embedding_configuration()
        kb = KnowledgeBase.objects.create(
            tenant_id=request.user.tenant_id,
            name=serializer.validated_data["name"].strip(),
            description=serializer.validated_data.get("description"),
            embedding_provider=provider,
            embedding_model=model_name,
        )
        return Response(KnowledgeBaseSerializer(kb).data, status=status.HTTP_201_CREATED)


class DocumentListCreateView(APIView):
    def get(self, request, kb_id):
        kb = tenant_knowledge_base(request.user, kb_id)
        if kb is None:
            return Response({"detail": "Knowledge base not found"}, status=404)
        documents = Document.objects.filter(tenant_id=request.user.tenant_id, knowledge_base=kb)
        return Response(DocumentSerializer(documents, many=True).data)

    def post(self, request, kb_id):
        kb = tenant_knowledge_base(request.user, kb_id)
        if kb is None:
            return Response({"detail": "Knowledge base not found"}, status=404)
        serializer = DocumentIngestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        content = serializer.validated_data["content"]
        pieces = split_text(content)
        if not pieces:
            return Response({"detail": "Document does not contain indexable text"}, status=422)
        try:
            embeddings = embed_texts(
                pieces, kb.embedding_provider, task_type="RETRIEVAL_DOCUMENT", model_name=kb.embedding_model
            )
            with transaction.atomic():
                document = Document.objects.create(
                    tenant_id=request.user.tenant_id,
                    knowledge_base=kb,
                    filename=serializer.validated_data["filename"].strip(),
                    status="indexing",
                    character_count=len(content),
                    chunk_count=len(pieces),
                )
                Chunk.objects.bulk_create([
                    Chunk(
                        tenant_id=request.user.tenant_id,
                        knowledge_base=kb,
                        document=document,
                        chunk_index=index,
                        content=piece,
                        embedding=embeddings[index],
                    )
                    for index, piece in enumerate(pieces)
                ])
                document.status = "indexed"
                document.save(update_fields=["status"])
        except GeminiProviderError as exc:
            return Response({"detail": str(exc)}, status=502)
        return Response(DocumentSerializer(document).data, status=status.HTTP_201_CREATED)


class QueryView(APIView):
    def post(self, request):
        serializer = QuerySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        kb = tenant_knowledge_base(request.user, data["knowledge_base_id"])
        if kb is None:
            return Response({"detail": "Knowledge base not found"}, status=404)
        try:
            result = answer_question(request.user.tenant_id, kb, data["question"], data.get("top_k", 5))
        except GeminiProviderError as exc:
            return Response({"detail": str(exc)}, status=502)
        AuditRecord.objects.create(
            tenant_id=request.user.tenant_id,
            knowledge_base=kb,
            question=data["question"],
            answer=result["answer"],
            sources=source_payload(result["sources"]),
            metrics=result["audit"],
        )
        return Response(result)


class EvaluationListCreateView(APIView):
    def get(self, request):
        runs = EvaluationRun.objects.filter(tenant_id=request.user.tenant_id)[:100]
        return Response(EvaluationRunSerializer(runs, many=True).data)

    def post(self, request):
        serializer = EvaluationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        kb = tenant_knowledge_base(request.user, data["knowledge_base_id"])
        if kb is None:
            return Response({"detail": "Knowledge base not found"}, status=404)

        retrieval_hits = []
        context_relevance_scores = []
        groundedness_scores = []
        case_details = []
        try:
            with transaction.atomic():
                run = EvaluationRun.objects.create(
                    tenant_id=request.user.tenant_id,
                    knowledge_base=kb,
                    name=data.get("name", "RAG evaluation"),
                    status="running",
                    case_count=len(data["cases"]),
                )
                for index, case in enumerate(data["cases"], start=1):
                    result = answer_question(request.user.tenant_id, kb, case["question"], data.get("top_k", 5))
                    evidence = "\n\n".join(source["content"] for source in result["sources"])
                    candidate = case.get("candidate_answer") or ""
                    audit = result["audit"]
                    if candidate:
                        from .services.gemini import audit_with_gemini
                        audit = audit_with_gemini(candidate, evidence)
                    retrieval_hits.append(1.0 if result["sources"] else 0.0)
                    relevance = None
                    if case.get("expected_answer"):
                        relevance = lexical_relevance(case["expected_answer"], evidence)
                        context_relevance_scores.append(relevance)
                    groundedness_scores.append(audit["answer_groundedness"])
                    AuditRecord.objects.create(
                        tenant_id=request.user.tenant_id,
                        knowledge_base=kb,
                        evaluation_run=run,
                        question=case["question"],
                        answer=result["answer"],
                        candidate_answer=candidate or None,
                        sources=source_payload(result["sources"]),
                        metrics=audit,
                    )
                    case_details.append({
                        "case": index,
                        "question": case["question"],
                        "retrieval_hit": bool(result["sources"]),
                        "context_relevance": relevance,
                        "answer_groundedness": audit["answer_groundedness"],
                        "hallucination_risk": audit["hallucination_risk"],
                        "risk_level": audit["risk_level"],
                        "unsupported_terms": audit.get("unsupported_terms", []),
                        "unsupported_claims": audit.get("unsupported_claims", []),
                        "contradictions": audit.get("contradictions", []),
                        "source_count": len(result["sources"]),
                        "scoring_method": audit.get("scoring_method"),
                    })
                avg = lambda values: round(mean(values), 4) if values else None
                methods = {detail["scoring_method"] for detail in case_details}
                scoring_method = methods.pop() if len(methods) == 1 else "mixed"
                run.metrics = {
                    "retrieval_hit_rate": avg(retrieval_hits),
                    "context_relevance": avg(context_relevance_scores),
                    "answer_groundedness": avg(groundedness_scores),
                    "hallucination_rate_estimate": avg([1.0 - score for score in groundedness_scores]),
                    "case_count": len(data["cases"]),
                    "scoring_method": scoring_method,
                    "cases": case_details,
                    "interpretation": (
                        "Gemini LLM-as-judge estimate when configured; otherwise lexical overlap heuristic. "
                        "Neither is ground truth. Use human-labelled review for final conclusions."
                    ),
                }
                run.status = "completed"
                run.save(update_fields=["metrics", "status"])
        except GeminiProviderError as exc:
            return Response({"detail": str(exc)}, status=502)
        return Response(EvaluationRunSerializer(run).data, status=status.HTTP_201_CREATED)


class EvaluationDetailView(APIView):
    def get(self, request, run_id):
        try:
            run = EvaluationRun.objects.get(id=run_id, tenant_id=request.user.tenant_id)
        except EvaluationRun.DoesNotExist:
            return Response({"detail": "Evaluation run not found"}, status=404)
        records = AuditRecord.objects.filter(
            tenant_id=request.user.tenant_id, evaluation_run=run
        ).order_by("created_at")
        payload = EvaluationRunSerializer(run).data
        payload["records"] = AuditRecordSerializer(records, many=True).data
        return Response(payload)
