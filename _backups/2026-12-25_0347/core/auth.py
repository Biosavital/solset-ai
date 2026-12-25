from rest_framework_simplejwt.authentication import JWTAuthentication as BaseJWTAuth
from core.client_auth import ClientJWTAuthentication as BaseClientJWTAuth
from core.request_context import set_current_request


class AuditableJWTAuthentication(BaseJWTAuth):
    """نسخه‌ای از JWT auth که DRF request را در thread-local ذخیره می‌کند"""

    def authenticate(self, request):
        result = super().authenticate(request)
        if result is not None:
            set_current_request(request)
        return result


class AuditableClientJWTAuthentication(BaseClientJWTAuth):
    """نسخه‌ای از Client JWT auth که DRF request را در thread-local ذخیره می‌کند"""

    def authenticate(self, request):
        result = super().authenticate(request)
        if getattr(request, '_client', None) is not None:
            set_current_request(request)
        return result