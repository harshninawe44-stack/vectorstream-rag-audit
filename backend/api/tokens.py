"""Short-lived workspace-aware access tokens."""
from datetime import datetime, timedelta, timezone
import jwt
from django.conf import settings


def create_access_token(user):
    now = datetime.now(timezone.utc)
    claims = {
        "sub": str(user.id),
        "tenant_id": str(user.tenant_id),
        "iat": now,
        "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        "iss": "vectorstream",
    }
    return jwt.encode(claims, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
