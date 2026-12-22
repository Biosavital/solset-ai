from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.crm.views import LeadViewSet, ActivityViewSet

router = DefaultRouter()
router.register('leads', LeadViewSet, basename='lead')
router.register('activities', ActivityViewSet, basename='activity')

urlpatterns = [
    path('', include(router.urls)),
]