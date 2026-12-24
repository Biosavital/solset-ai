from django.db import connection
from django.core.cache import cache
from django.conf import settings
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
import time


@api_view(['GET'])
@permission_classes([AllowAny])
def health(request):
    """Health check for monitoring / load balancer / uptime"""
    checks = {
        'status': 'ok',
        'timestamp': time.time(),
        'checks': {},
        'version': getattr(settings, 'APP_VERSION', '0.1.0'),
    }

    # Database
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
        checks['checks']['database'] = 'ok'
    except Exception as e:
        checks['checks']['database'] = f'error: {e}'
        checks['status'] = 'degraded'

    # Cache
    try:
        cache.set('_health_check', 'ok', 5)
        val = cache.get('_health_check')
        checks['checks']['cache'] = 'ok' if val == 'ok' else 'not configured'
    except Exception:
        checks['checks']['cache'] = 'not configured'

    http_status = (
        status.HTTP_200_OK if checks['status'] == 'ok'
        else status.HTTP_503_SERVICE_UNAVAILABLE
    )
    return Response(checks, status=http_status)