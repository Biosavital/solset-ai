from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.projects.portal_views import PortalProjectViewSet

router = DefaultRouter()
router.register("projects", PortalProjectViewSet, basename="portal-project")

urlpatterns = [path("", include(router.urls))]