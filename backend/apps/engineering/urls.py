from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.engineering.views import (
    EngineeringAssessmentViewSet,
    EngineeringAttachmentViewSet,
    EngineeringMembersView,
    EngineeringReportVersionViewSet,
)

router = DefaultRouter()
router.register("assessments", EngineeringAssessmentViewSet, basename="engineering-assessment")
router.register("report-versions", EngineeringReportVersionViewSet, basename="engineering-report-version")
router.register("attachments", EngineeringAttachmentViewSet, basename="engineering-attachment")

urlpatterns = [
    path("members/", EngineeringMembersView.as_view(), name="engineering-members"),
    path("", include(router.urls)),
]
