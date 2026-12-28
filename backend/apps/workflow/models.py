from django.db import models


class Workflow(models.Model):
    """
    Workflow definition — states + transitions + role-based actions.
    
    entity_type: string key ("project" | "document" | "ticket" | "meeting")
    tenant=None → global default; tenant=X → tenant-specific override
    """
    code = models.CharField(max_length=64)
    name = models.CharField(max_length=200)
    entity_type = models.CharField(max_length=32, db_index=True)
    description = models.TextField(blank=True)

    states = models.JSONField(
        help_text="List of {code, label, is_final} objects"
    )
    initial_state = models.CharField(max_length=32)
    transitions = models.JSONField(
        help_text="List of {from, to, action, roles, requires_reason}"
    )

    tenant = models.ForeignKey(
        "core.Tenant",
        on_delete=models.CASCADE,
        null=True, blank=True,
        related_name="workflows",
        help_text="NULL = global default, non-NULL = tenant override",
    )

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("code", "tenant")]
        ordering = ["entity_type", "code"]
        indexes = [
            models.Index(fields=["entity_type", "tenant", "is_active"]),
        ]

    def __str__(self):
        scope = self.tenant.code if self.tenant else "global"
        return f"{self.code} ({self.entity_type}, {scope})"


class WorkflowLog(models.Model):
    """
    Generic workflow audit log for any entity type.
    """
    workflow = models.ForeignKey(
        Workflow, on_delete=models.PROTECT, related_name="logs"
    )
    entity_type = models.CharField(max_length=32, db_index=True)
    entity_id = models.CharField(max_length=64, db_index=True)

    from_state = models.CharField(max_length=32)
    to_state = models.CharField(max_length=32)
    action = models.CharField(max_length=32)
    actor = models.ForeignKey(
        "core.User",
        on_delete=models.PROTECT,
        related_name="workflow_actions",
    )
    reason = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["entity_type", "entity_id", "created_at"]),
            models.Index(fields=["workflow", "created_at"]),
        ]

    def __str__(self):
        return f"{self.entity_type}#{self.entity_id} {self.from_state}→{self.to_state}"