from django.contrib import admin
from apps.workflow.models import Workflow, WorkflowLog


@admin.register(Workflow)
class WorkflowAdmin(admin.ModelAdmin):
    list_display = ("code", "entity_type", "tenant", "initial_state", "is_active")
    list_filter = ("entity_type", "is_active", "tenant")
    search_fields = ("code", "name")
    readonly_fields = ("created_at", "updated_at")


@admin.register(WorkflowLog)
class WorkflowLogAdmin(admin.ModelAdmin):
    list_display = ("entity_type", "entity_id", "from_state", "to_state", "action", "actor", "created_at")
    list_filter = ("entity_type", "action", "workflow")
    search_fields = ("entity_id", "actor__email")
    readonly_fields = ("workflow", "entity_type", "entity_id", "from_state", "to_state", "action", "actor", "reason", "created_at")

    def has_add_permission(self, request):
        return False