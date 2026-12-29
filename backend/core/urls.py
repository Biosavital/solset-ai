from django.urls import path, include
from rest_framework.routers import DefaultRouter
from core.views import (
    MeView,
    MeOverviewView,
    RegisterView,
    TeamMembersView,
    TeamMemberDetailView,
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
    PortalBrandingView,
    PortalMeView,
    PortalLeadsView,
    PortalLeadDetailView,
    PortalLeadActivitiesView,
    PortalLeadLogsView,
    ClientViewSet,
    ClientSetupVerifyView,
    ClientSetupView,
    AuditLogViewSet,
    TenantViewSet,
    OnlineUsersView,
)

router = DefaultRouter()
router.register('roles', RoleViewSet, basename='role')
router.register('clients', ClientViewSet, basename='client-admin')
router.register('audit-logs', AuditLogViewSet, basename='audit-log')
router.register('tenants', TenantViewSet, basename='tenant')

urlpatterns = [
    path('me/', MeView.as_view(), name='me'),
    path('me/widgets/', UserWidgetsView.as_view(), name='me-widgets'),
    path('me/overview/', MeOverviewView.as_view(), name='me-overview'),
    path('register/', RegisterView.as_view(), name='register'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('profile/change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('team/members/', TeamMembersView.as_view(), name='team-members'),
    path('team/members/<int:pk>/', TeamMemberDetailView.as_view(), name='team-member-detail'),
    path('invitations/', InvitationListCreateView.as_view(), name='invitations'),
    path('invitations/lookup/', InvitationLookupView.as_view(), name='invitation-lookup'),
    path('invitations/<int:pk>/', InvitationDetailView.as_view(), name='invitation-detail'),
    path('tenant/branding/', TenantBrandingView.as_view(), name='tenant-branding'),
    path('currency-rate/', CurrencyRateView.as_view(), name='currency-rate'),
    path('online-users/', OnlineUsersView.as_view(), name='online-users'),

    path('client/token/', ClientTokenObtainView.as_view(), name='client-token'),
    path('client/setup/verify/', ClientSetupVerifyView.as_view(), name='client-setup-verify'),
    path('client/setup/', ClientSetupView.as_view(), name='client-setup'),

    path('portal/me/', PortalMeView.as_view(), name='portal-me'),
    path('portal/branding/', PortalBrandingView.as_view(), name='portal-branding'),
    path('portal/leads/', PortalLeadsView.as_view(), name='portal-leads'),
    path('portal/leads/<str:code>/', PortalLeadDetailView.as_view(), name='portal-lead-detail'),
    path('portal/leads/<str:code>/activities/', PortalLeadActivitiesView.as_view(), name='portal-lead-activities'),
    path('portal/leads/<str:code>/logs/', PortalLeadLogsView.as_view(), name='portal-lead-logs'),

    path('', include(router.urls)),
]