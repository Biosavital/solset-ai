from django.urls import path

from apps.crm.views import PublicInquiryCreateView

urlpatterns = [
    path('inquiries/', PublicInquiryCreateView.as_view(), name='public-inquiry-create'),
]
