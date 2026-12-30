from django.contrib import admin
from .models import Lead, PublicInquiry, InquirySite


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'contact_name', 'phone', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('title', 'contact_name', 'phone')


class InquirySiteInline(admin.TabularInline):
    model = InquirySite
    extra = 0


@admin.register(PublicInquiry)
class PublicInquiryAdmin(admin.ModelAdmin):
    list_display = (
        'reference', 'title', 'full_name', 'status', 'source',
        'total_capacity_kw', 'site_count', 'created_at',
    )
    list_filter = ('status', 'source', 'intake_mode', 'installation_type', 'contract_type')
    search_fields = ('reference', 'title', 'full_name', 'email', 'phone', 'company')
    readonly_fields = (
        'reference', 'tenant', 'intake_mode', 'capacity_per_unit_kw',
        'unit_count', 'total_capacity_kw', 'site_count', 'province_distribution',
        'consent_given', 'consent_version', 'consent_at', 'consent_policy_url',
        'converted_lead', 'converted_by', 'converted_at', 'created_at', 'updated_at',
    )
    inlines = [InquirySiteInline]