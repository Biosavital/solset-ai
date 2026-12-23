from django.urls import path, include
from rest_framework.routers import DefaultRouter
from core.views import (
    MeView,
    RegisterView,
    TeamMembersView,
    InvitationListCreateView,
    InvitationDetailView,
    InvitationLookupView,
    ProfileView,
    ChangePasswordView,
    TenantBrandingView,
    CurrencyRateView,
    UserWidgetsView,
    RoleViewSet,
    ClientTokenObtainView,
    PortalMeView,
)

router = DefaultRouter()
router.register('roles', RoleViewSet, basename='role')

urlpatterns = [
    path('me/', MeView.as_view(), name='me'),
    path('me/widgets/', UserWidgetsView.as_view(), name='me-widgets'),
    path('register/', RegisterView.as_view(), name='register'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('profile/change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('team/members/', TeamMembersView.as_view(), name='team-members'),
    path('invitations/', InvitationListCreateView.as_view(), name='invitations'),
    path('invitations/lookup/', InvitationLookupView.as_view(), name='invitation-lookup'),
    path('invitations/<int:pk>/', InvitationDetailView.as_view(), name='invitation-detail'),
    path('tenant/branding/', TenantBrandingView.as_view(), name='tenant-branding'),
    path('currency-rate/', CurrencyRateView.as_view(), name='currency-rate'),

    # Client (کارفرما) endpoints
    path('client/token/', ClientTokenObtainView.as_view(), name='client-token'),
    path('portal/me/', PortalMeView.as_view(), name='portal-me'),

    path('', include(router.urls)),
]