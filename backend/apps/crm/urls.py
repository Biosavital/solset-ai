from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.crm.views import LeadViewSet, ActivityViewSet, ProjectLogViewSet

router = DefaultRouter()
router.register('leads', LeadViewSet, basename='lead')
router.register('activities', ActivityViewSet, basename='activity')
router.register('logs', ProjectLogViewSet, basename='project-log')

urlpatterns = [
    path('', include(router.urls)),
]