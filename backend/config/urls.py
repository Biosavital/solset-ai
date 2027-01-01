from django.contrib import admin
from django.urls import path, include
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework_simplejwt.views import TokenRefreshView
from core.views import UserTokenObtainPairView
from core.health import health

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health/', health, name='health'),

    # API Documentation (Swagger)
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),

    # Core API — me/, register/, profile/, team/, invitations/,
    # tenant/, currency-rate/, online-users/, client/, portal/,
    # roles/, clients/, audit-logs/, tenants/, me/widgets/
    path('api/', include('core.urls')),

    # CRM API
    path('api/crm/', include('apps.crm.urls')),
    path('api/public/', include('apps.crm.public_urls')),
    path('api/', include('apps.projects.urls')),
    path('api/engineering/', include('apps.engineering.urls')),
    path('api/commercial/', include('apps.commercial.urls')),
    path('api/portal/', include('apps.projects.portal_urls')),

    # JWT Auth
    path('api/token/', UserTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]