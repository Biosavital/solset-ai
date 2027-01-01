from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.commercial.views import (
    ApprovalViewSet,
    ContractViewSet,
    ProposalViewSet,
)

router = DefaultRouter()
router.register("proposals", ProposalViewSet, basename="commercial-proposal")
router.register("contracts", ContractViewSet, basename="commercial-contract")
router.register("approvals", ApprovalViewSet, basename="commercial-approval")

urlpatterns = [
    path("", include(router.urls)),
]
