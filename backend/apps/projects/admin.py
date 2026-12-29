from django.contrib import admin
from . import models


class MilestoneInline(admin.TabularInline):
    model = models.Milestone
    extra = 0


class PaymentInline(admin.TabularInline):
    model = models.Payment
    extra = 0


class DocumentInline(admin.TabularInline):
    model = models.Document
    extra = 0


class ProcurementItemInline(admin.TabularInline):
    model = models.ProcurementItem
    extra = 0
    fields = (
        "name", "wbs_code", "vendor", "po_number", "po_date",
        "expected_delivery", "actual_delivery", "status", "is_long_lead",
    )


class ProgressSnapshotInline(admin.TabularInline):
    model = models.ProgressSnapshot
    extra = 0
    fields = (
        "period", "e_progress", "p_progress", "c_progress", "f_progress",
        "narrative", "file",
    )


@admin.register(models.Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = (
        "code", "name", "client", "status", "section",
        "e_progress", "p_progress", "c_progress", "f_progress", "created_at",
    )
    list_filter = ("status", "section", "tenant")
    search_fields = ("code", "name", "client__name")
    readonly_fields = ("created_at", "updated_at", "created_by")
    inlines = [
        MilestoneInline, PaymentInline, DocumentInline,
        ProcurementItemInline, ProgressSnapshotInline,
    ]

    fieldsets = (
        ("Identity", {"fields": ("tenant", "code", "name", "description", "client", "lead")}),
        ("Workflow", {"fields": ("status",)}),
        ("EPC-F", {"fields": ("section", "e_progress", "p_progress", "c_progress", "f_progress")}),
        ("Schedule & Finance", {"fields": ("start_date", "end_date", "budget", "currency", "delay_cause")}),
        ("Audit", {"fields": ("created_by", "created_at", "updated_at")}),
    )

    def save_model(self, request, obj, form, change):
        if not change and not obj.created_by_id:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(models.Milestone)
class MilestoneAdmin(admin.ModelAdmin):
    list_display = ("project", "name", "due_date", "completed_at", "progress", "weight")
    search_fields = ("name", "project__code")


@admin.register(models.Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("project", "amount", "currency", "status", "due_date", "paid_at", "invoice_no")
    list_filter = ("status", "currency")
    search_fields = ("invoice_no", "project__code")


@admin.register(models.Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("project", "name", "type", "visibility", "uploaded_at")
    list_filter = ("visibility", "type")
    search_fields = ("name", "project__code")
@admin.register(models.ProjectWorkflowLog)
class ProjectWorkflowLogAdmin(admin.ModelAdmin):
    list_display = ("project", "action", "from_state", "to_state", "actor", "created_at")
    list_filter = ("action", "from_state", "to_state")
    search_fields = ("project__code", "reason")
    readonly_fields = ("created_at",)


@admin.register(models.Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("id", "project", "source", "subject", "status", "priority", "created_by", "created_at")
    list_filter = ("source", "status", "priority")
    search_fields = ("subject", "body", "project__code")


@admin.register(models.TicketMessage)
class TicketMessageAdmin(admin.ModelAdmin):
    list_display = ("ticket", "author", "created_at")
    search_fields = ("body",)


@admin.register(models.MeetingRequest)
class MeetingRequestAdmin(admin.ModelAdmin):
    list_display = ("project", "requested_by", "proposed_date", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("purpose", "project__code")


@admin.register(models.ProcurementItem)
class ProcurementItemAdmin(admin.ModelAdmin):
    list_display = (
        "project", "name", "wbs_code", "vendor", "po_date",
        "expected_delivery", "status", "is_long_lead",
    )
    list_filter = ("status", "is_long_lead", "project")
    search_fields = ("name", "vendor", "po_number", "project__code")


@admin.register(models.ProgressSnapshot)
class ProgressSnapshotAdmin(admin.ModelAdmin):
    list_display = (
        "project", "period", "e_progress", "p_progress",
        "c_progress", "f_progress", "created_at",
    )
    list_filter = ("project",)
    search_fields = ("narrative", "project__code")
