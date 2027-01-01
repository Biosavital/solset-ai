from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.projects.dashboard_views import ManagementOverviewView
from apps.projects.views import (
    ProjectViewSet, TicketViewSet, MeetingRequestViewSet, DocumentViewSet,
    ProgramViewSet, PackageViewSet, SiteViewSet,
    DeliveryViewSet, InstallationUnitViewSet,
)

router = DefaultRouter()
router.register("projects", ProjectViewSet, basename="project")
router.register("tickets", TicketViewSet, basename="ticket")
router.register("meeting-requests", MeetingRequestViewSet, basename="meeting-request")
router.register("documents", DocumentViewSet, basename="document")
router.register("programs", ProgramViewSet, basename="program")
router.register("packages", PackageViewSet, basename="package")
router.register("sites", SiteViewSet, basename="site")
router.register("deliveries", DeliveryViewSet, basename="delivery")
router.register(
    "installation-units", InstallationUnitViewSet, basename="installation-unit",
)

urlpatterns = [
    path(
        "dashboard/management/overview/",
        ManagementOverviewView.as_view(),
        name="dashboard-management-overview",
    ),
    path("", include(router.urls)),
]