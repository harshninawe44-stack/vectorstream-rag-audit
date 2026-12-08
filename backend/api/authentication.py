"""JWT authentication that resolves both user and tenant from signed claims."""
from uuid import UUID
import jwt
from django.conf import settings
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed
from .models import WorkspaceUser


class TenantJWTAuthentication(BaseAuthentication):
    keyword = b"bearer"

    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts:
            return None
        if parts[0].lower() != self.keyword:
            return None
        if len(parts) != 2:
            raise AuthenticationFailed("Invalid authorization header")
        try:
            payload = jwt.decode(parts[1], settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
            user_id = UUID(payload["sub"])
            tenant_id = UUID(payload["tenant_id"])
        except (jwt.InvalidTokenError, KeyError, ValueError, TypeError) as exc:
            raise AuthenticationFailed("Valid bearer token required") from exc

        try:
            user = WorkspaceUser.objects.select_related("tenant").get(
                id=user_id, tenant_id=tenant_id, is_active=True
            )
        except WorkspaceUser.DoesNotExist as exc:
            raise AuthenticationFailed("User or workspace is no longer active") from exc
        return user, payload

    def authenticate_header(self, request):
        return "Bearer"
