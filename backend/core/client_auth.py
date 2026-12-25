import jwt
from datetime import timedelta, datetime, timezone as dt_timezone
from django.conf import settings
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import BasePermission

from core.models import Client


ACCESS_TOKEN_LIFETIME = timedelta(hours=2)
REFRESH_TOKEN_LIFETIME = timedelta(days=7)


def _now():
    return datetime.now(dt_timezone.utc)


def create_client_tokens(client):
    now = _now()
    access_payload = {
        'client_id': client.id,
        'actor_type': 'client',
        'token_type': 'access',
        'iat': int(now.timestamp()),
        'exp': int((now + ACCESS_TOKEN_LIFETIME).timestamp()),
    }
    refresh_payload = {
        'client_id': client.id,
        'actor_type': 'client',
        'token_type': 'refresh',
        'iat': int(now.timestamp()),
        'exp': int((now + REFRESH_TOKEN_LIFETIME).timestamp()),
    }
    access = jwt.encode(access_payload, settings.SECRET_KEY, algorithm='HS256')
    refresh = jwt.encode(refresh_payload, settings.SECRET_KEY, algorithm='HS256')
    return {'access': access, 'refresh': refresh}


class ClientJWTAuthentication(BaseAuthentication):
    def authenticate(self, request):
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return None

        token = auth_header.split(' ', 1)[1]
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
        except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
            # Not our token - let next authenticator (simplejwt) handle it
            return None

        if payload.get('actor_type') != 'client':
            return None

        if payload.get('token_type') != 'access':
            raise AuthenticationFailed('نوع توکن اشتباه است')

        try:
            client = Client.objects.get(id=payload.get('client_id'), is_active=True)
        except Client.DoesNotExist:
            raise AuthenticationFailed('کارفرما یافت نشد یا غیرفعال است')

        request._client = client
        # Return (None, payload) so IsAuthenticated rejects it,
        # but IsClient (which checks request._client) accepts it
        return (None, payload)


class IsClient(BasePermission):
    """مجوز پورتال: توکن کارفرما (Client JWT) یا کاربر داخلی با نقش client (مسیر قدیمی/تست) یا سوپریوزر."""
    def has_permission(self, request, view):
        if getattr(request, '_client', None):
            return True
        user = getattr(request, 'user', None)
        if not (user and getattr(user, 'is_authenticated', False)):
            return False
        if getattr(user, 'is_superuser', False):
            return True
        role = getattr(user, 'role', None)
        return bool(role and getattr(role, 'code', None) == 'client')
