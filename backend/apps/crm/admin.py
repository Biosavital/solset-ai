from django.contrib import admin
from .models import (
    Lead,
    PublicInquiry,
    InquirySite,
    QualificationRuleSet,
    QualificationAssessment,
)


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
        'qualification_status', 'priority_tier', 'complexity_tier', 'track',
        'total_capacity_kw', 'site_count', 'assigned_to', 'sla_due_at',
        'created_at',
    )
    list_filter = (
        'status', 'source', 'intake_mode', 'installation_type', 'contract_type',
        'qualification_status', 'priority_tier', 'complexity_tier', 'track',
    )
    search_fields = ('reference', 'title', 'full_name', 'email', 'phone', 'company')
    readonly_fields = (
        'reference', 'tenant', 'intake_mode', 'capacity_per_unit_kw',
        'unit_count', 'total_capacity_kw', 'site_count', 'province_distribution',
        'consent_given', 'consent_version', 'consent_at', 'consent_policy_url',
        'qualification_status', 'priority_score', 'priority_tier',
        'complexity_score', 'complexity_tier', 'track', 'ruleset_version',
        'assessed_at', 'assessed_by', 'assigned_at', 'sla_due_at',
        'awaiting_info_at', 'converted_lead', 'converted_by', 'converted_at',
        'created_at', 'updated_at',
    )
    inlines = [InquirySiteInline]


@admin.register(QualificationRuleSet)
class QualificationRuleSetAdmin(admin.ModelAdmin):
    list_display = ('version', 'name', 'is_active', 'created_by', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name',)
    readonly_fields = (
        'version', 'name', 'config', 'is_active', 'created_by', 'created_at',
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(QualificationAssessment)
class QualificationAssessmentAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'inquiry', 'ruleset_version', 'eligibility_status',
        'priority_score', 'priority_tier', 'complexity_score', 'complexity_tier',
        'track', 'assessed_by', 'created_at',
    )
    list_filter = (
        'eligibility_status', 'priority_tier', 'complexity_tier', 'track',
        'ruleset_version',
    )
    search_fields = ('inquiry__reference', 'inquiry__full_name', 'inquiry__company')
    readonly_fields = (
        'inquiry', 'ruleset', 'ruleset_version', 'eligibility_status', 'eligible',
        'gates', 'missing_fields', 'priority_score', 'priority_tier',
        'priority_breakdown', 'complexity_score', 'complexity_tier',
        'complexity_breakdown', 'track', 'track_auto', 'track_reason',
        'requires_human_review', 'notes', 'assessed_by', 'created_at',
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
