"""Initial PostgreSQL/pgvector schema. Vector extension is skipped on SQLite tests."""
import uuid
from django.db import migrations, models
import django.db.models.deletion
import pgvector.django
import django.utils.timezone


def enable_vector_extension(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        with schema_editor.connection.cursor() as cursor:
            cursor.execute("CREATE EXTENSION IF NOT EXISTS vector")


def disable_vector_extension(apps, schema_editor):
    # Do not drop the shared extension; other databases may depend on it.
    return None


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.RunPython(enable_vector_extension, disable_vector_extension),
        migrations.CreateModel(
            name="Tenant",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=160)),
                ("slug", models.SlugField(max_length=80, unique=True)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="WorkspaceUser",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("email", models.EmailField(max_length=255)),
                ("password_hash", models.CharField(max_length=255)),
                ("full_name", models.CharField(max_length=160)),
                ("role", models.CharField(default="admin", max_length=30)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="users", to="api.tenant")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="KnowledgeBase",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=160)),
                ("description", models.TextField(blank=True, null=True)),
                ("embedding_provider", models.CharField(default="hashing", max_length=30)),
                ("embedding_model", models.CharField(default="feature-hashing-v1", max_length=100)),
                ("embedding_dimensions", models.PositiveSmallIntegerField(default=768)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="knowledge_bases", to="api.tenant")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="Document",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("filename", models.CharField(max_length=255)),
                ("status", models.CharField(choices=[("indexing", "Indexing"), ("indexed", "Indexed"), ("failed", "Failed")], default="indexing", max_length=30)),
                ("character_count", models.PositiveIntegerField(default=0)),
                ("chunk_count", models.PositiveIntegerField(default=0)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("knowledge_base", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="documents", to="api.knowledgebase")),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="documents", to="api.tenant")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="Chunk",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("chunk_index", models.PositiveIntegerField()),
                ("content", models.TextField()),
                ("embedding", pgvector.django.VectorField(dimensions=768)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("document", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="chunks", to="api.document")),
                ("knowledge_base", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="chunks", to="api.knowledgebase")),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="chunks", to="api.tenant")),
            ],
            options={"ordering": ["chunk_index"]},
        ),
        migrations.CreateModel(
            name="EvaluationRun",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("name", models.CharField(max_length=160)),
                ("status", models.CharField(default="running", max_length=30)),
                ("metrics", models.JSONField(default=dict)),
                ("case_count", models.PositiveIntegerField(default=0)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("knowledge_base", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="evaluation_runs", to="api.knowledgebase")),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="evaluation_runs", to="api.tenant")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="AuditRecord",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("question", models.TextField()),
                ("answer", models.TextField()),
                ("candidate_answer", models.TextField(blank=True, null=True)),
                ("sources", models.JSONField(default=list)),
                ("metrics", models.JSONField(default=dict)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("evaluation_run", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="records", to="api.evaluationrun")),
                ("knowledge_base", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="audit_records", to="api.knowledgebase")),
                ("tenant", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="audit_records", to="api.tenant")),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="workspaceuser",
            constraint=models.UniqueConstraint(fields=("tenant", "email"), name="uq_workspace_email"),
        ),
        migrations.AddConstraint(
            model_name="chunk",
            constraint=models.UniqueConstraint(fields=("document", "chunk_index"), name="uq_document_chunk_index"),
        ),
        migrations.AddIndex(model_name="knowledgebase", index=models.Index(fields=["tenant", "created_at"], name="kb_tenant_created_idx")),
        migrations.AddIndex(model_name="document", index=models.Index(fields=["tenant", "knowledge_base"], name="doc_tenant_kb_idx")),
        migrations.AddIndex(model_name="chunk", index=models.Index(fields=["tenant", "knowledge_base"], name="chunk_tenant_kb_idx")),
        migrations.AddIndex(model_name="evaluationrun", index=models.Index(fields=["tenant", "created_at"], name="eval_tenant_created_idx")),
        migrations.AddIndex(model_name="auditrecord", index=models.Index(fields=["tenant", "created_at"], name="audit_tenant_created_idx")),
    ]
