from django.urls import path
from core.views import (
    MeView,
    RegisterView,
    TeamMembersView,
    InvitationListCreateView,
    InvitationDetailView,
    InvitationLookupView,
    ProfileView,
    ChangePasswordView,
)

urlpatterns = [
    path('me/', MeView.as_view(), name='me'),
    path('register/', RegisterView.as_view(), name='register'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('profile/change-password/', ChangePasswordView.as_view(), name='change-password'),
    path('team/members/', TeamMembersView.as_view(), name='team-members'),
    path('invitations/', InvitationListCreateView.as_view(), name='invitations'),
    path('invitations/lookup/', InvitationLookupView.as_view(), name='invitation-lookup'),
    path('invitations/<int:pk>/', InvitationDetailView.as_view(), name='invitation-detail'),
]