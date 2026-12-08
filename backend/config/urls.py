from django.urls import path
from api import views
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.permissions import AllowAny

urlpatterns = [
    path("health", views.health, name="health"),
    path("api/schema", SpectacularAPIView.as_view(permission_classes=[AllowAny]), name="schema"),
    path("docs", SpectacularSwaggerView.as_view(url_name="schema", permission_classes=[AllowAny]), name="swagger-ui"),
    path("api/v1/auth/register", views.RegisterView.as_view(), name="auth-register"),
    path("api/v1/auth/login", views.LoginView.as_view(), name="auth-login"),
    path("api/v1/auth/me", views.MeView.as_view(), name="auth-me"),
    path("api/v1/dashboard/summary", views.DashboardSummaryView.as_view(), name="dashboard-summary"),
    path("api/v1/knowledge-bases", views.KnowledgeBaseListCreateView.as_view(), name="knowledge-bases"),
    path("api/v1/knowledge-bases/<uuid:kb_id>/documents", views.DocumentListCreateView.as_view(), name="documents"),
    path("api/v1/query", views.QueryView.as_view(), name="query"),
    path("api/v1/evaluations", views.EvaluationListCreateView.as_view(), name="evaluations"),
    path("api/v1/evaluations/<uuid:run_id>", views.EvaluationDetailView.as_view(), name="evaluation-detail"),
]
