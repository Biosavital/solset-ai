from django.contrib import admin

from . import models


class EngineeringReportVersionInline(admin.TabularInline):
    model = models.EngineeringReportVersion
    extra = 0
    readonly_fields = (
        "version", "status", "submitted_at", "approved_at",
        "published_at", "created_by", "created_at",
    )


class EngineeringAttachmentInline(admin.TabularInline):
    model = models.EngineeringAttachment
    extra = 0
    readonly_fields = ("uploaded_by", "uploaded_at")


@admin.register(models.EngineeringAssessment)
class EngineeringAssessmentAdmin(admin.ModelAdmin):
    list_display = (
        "id", "title", "tenant", "inquiry", "lead", "project",
        "responsible_engineer", "assigned_approver", "created_at",
    )
    list_filter = ("tenant",)
    search_fields = ("title", "scope_summary")
    readonly_fields = ("tenant", "created_by", "created_at", "updated_at")
    inlines = [EngineeringReportVersionInline, EngineeringAttachmentInline]


@admin.register(models.EngineeringReportVersion)
class EngineeringReportVersionAdmin(admin.ModelAdmin):
    list_display = (
        "id", "assessment", "version", "status",
        "approved_by", "published_by", "created_at",
    )
    list_filter = ("status",)
    search_fields = ("assessment__title", "summary")
    readonly_fields = (
        "assessment", "version", "assumptions_snapshot", "inputs_snapshot",
        "checklist_snapshot", "created_by", "created_at", "updated_at",
        "submitted_by", "submitted_at", "approved_by", "approved_at",
        "rejected_by", "rejected_at", "published_by", "published_at",
    )


@admin.register(models.EngineeringAttachment)
class EngineeringAttachmentAdmin(admin.ModelAdmin):
    list_display = ("id", "assessment", "kind", "original_filename", "uploaded_by", "uploaded_at")
    list_filter = ("kind",)
    search_fields = ("original_filename", "description")
    readonly_fields = ("assessment", "uploaded_by", "uploaded_at", "original_filename")
