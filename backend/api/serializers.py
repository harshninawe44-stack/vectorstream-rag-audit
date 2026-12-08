"""Input validation and stable API response serializers."""
from rest_framework import serializers
from .models import AuditRecord, Document, EvaluationRun, KnowledgeBase, Tenant, WorkspaceUser


class RegisterSerializer(serializers.Serializer):
    organization_name = serializers.CharField(min_length=2, max_length=160)
    full_name = serializers.CharField(min_length=2, max_length=160)
    email = serializers.EmailField(max_length=255)
    password = serializers.CharField(min_length=10, max_length=128, trim_whitespace=False, write_only=True)


class LoginSerializer(serializers.Serializer):
    organization_slug = serializers.CharField(min_length=2, max_length=80)
    email = serializers.EmailField(max_length=255)
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)


class UserSerializer(serializers.ModelSerializer):
    tenant_id = serializers.UUIDField(read_only=True)

    class Meta:
        model = WorkspaceUser
        fields = ["id", "tenant_id", "email", "full_name", "role"]


class TenantSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tenant
        fields = ["id", "name", "slug"]


class KnowledgeBaseCreateSerializer(serializers.Serializer):
    name = serializers.CharField(min_length=2, max_length=160)
    description = serializers.CharField(max_length=2000, allow_blank=True, allow_null=True, required=False)


class KnowledgeBaseSerializer(serializers.ModelSerializer):
    document_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = KnowledgeBase
        fields = ["id", "name", "description", "created_at", "document_count", "embedding_provider", "embedding_model"]


class DocumentIngestSerializer(serializers.Serializer):
    filename = serializers.CharField(min_length=1, max_length=255)
    content = serializers.CharField(min_length=20, max_length=1_000_000)


class DocumentSerializer(serializers.ModelSerializer):
    knowledge_base_id = serializers.UUIDField(read_only=True)

    class Meta:
        model = Document
        fields = ["id", "knowledge_base_id", "filename", "status", "character_count", "chunk_count", "created_at"]


class QuerySerializer(serializers.Serializer):
    knowledge_base_id = serializers.UUIDField()
    question = serializers.CharField(min_length=3, max_length=4000)
    top_k = serializers.IntegerField(min_value=1, max_value=20, default=5, required=False)


class EvaluationCaseSerializer(serializers.Serializer):
    question = serializers.CharField(min_length=3, max_length=4000)
    expected_answer = serializers.CharField(max_length=4000, allow_blank=True, allow_null=True, required=False)
    candidate_answer = serializers.CharField(max_length=8000, allow_blank=True, allow_null=True, required=False)


class EvaluationCreateSerializer(serializers.Serializer):
    knowledge_base_id = serializers.UUIDField()
    name = serializers.CharField(min_length=2, max_length=160, default="RAG evaluation", required=False)
    cases = EvaluationCaseSerializer(many=True, min_length=1, max_length=100)
    top_k = serializers.IntegerField(min_value=1, max_value=20, default=5, required=False)


class EvaluationRunSerializer(serializers.ModelSerializer):
    knowledge_base_id = serializers.UUIDField(read_only=True)

    class Meta:
        model = EvaluationRun
        fields = ["id", "knowledge_base_id", "name", "status", "metrics", "case_count", "created_at"]


class AuditRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = AuditRecord
        fields = ["id", "question", "answer", "candidate_answer", "sources", "metrics"]
