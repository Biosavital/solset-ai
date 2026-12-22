from django.urls import path
from core.views import (
    MeView,
    RegisterView,
    TeamMembersView,
    InvitationListCreateView,
    InvitationDetailView,
    InvitationLookupView,
)

urlpatterns = [
    path('me/', MeView.as_view(), name='me'),
    path('register/', RegisterView.as_view(), name='register'),
    path('team/members/', TeamMembersView.as_view(), name='team-members'),
    path('invitations/', InvitationListCreateView.as_view(), name='invitations'),
    path('invitations/lookup/', InvitationLookupView.as_view(), name='invitation-lookup'),
    path('invitations/<int:pk>/', InvitationDetailView.as_view(), name='invitation-detail'),
]