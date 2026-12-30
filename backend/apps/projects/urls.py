from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.projects.views import (
    ProjectViewSet, TicketViewSet, MeetingRequestViewSet, DocumentViewSet,
)

router = DefaultRouter()
router.register("projects", ProjectViewSet, basename="project")
router.register("tickets", TicketViewSet, basename="ticket")
router.register("meeting-requests", MeetingRequestViewSet, basename="meeting-request")
router.register("documents", DocumentViewSet, basename="document")

urlpatterns = [path("", include(router.urls))]