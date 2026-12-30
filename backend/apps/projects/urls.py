from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.projects.views import (
    ProjectViewSet, TicketViewSet, MeetingRequestViewSet, DocumentViewSet,
    ProgramViewSet, PackageViewSet, SiteViewSet,
)

router = DefaultRouter()
router.register("projects", ProjectViewSet, basename="project")
router.register("tickets", TicketViewSet, basename="ticket")
router.register("meeting-requests", MeetingRequestViewSet, basename="meeting-request")
router.register("documents", DocumentViewSet, basename="document")
router.register("programs", ProgramViewSet, basename="program")
router.register("packages", PackageViewSet, basename="package")
router.register("sites", SiteViewSet, basename="site")

urlpatterns = [path("", include(router.urls))]