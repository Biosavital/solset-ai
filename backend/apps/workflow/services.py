from django.db import transaction

from apps.workflow.models import Workflow, WorkflowLog


class WorkflowError(Exception):
    """Raised when a workflow transition is not allowed."""
    pass


_ENTITY_TYPE_MAP = {
    "Project": "project",
    "Document": "document",
    "Ticket": "ticket",
    "MeetingRequest": "meeting",
}


def entity_type_for(entity):
    cls_name = entity.__class__.__name__
    if cls_name not in _ENTITY_TYPE_MAP:
        raise WorkflowError(f"No entity_type mapping for {cls_name}")
    return _ENTITY_TYPE_MAP[cls_name]


def get_workflow(entity_type, tenant=None):
    if tenant is not None:
        wf = Workflow.objects.filter(
            entity_type=entity_type, tenant=tenant, is_active=True
        ).first()
        if wf:
            return wf
    return Workflow.objects.filter(
        entity_type=entity_type, tenant__isnull=True, is_active=True
    ).first()


def _entity_tenant_id(entity):
    """Tenant of an entity: own FK, else its project's tenant (tickets/meetings/docs)."""
    tenant_id = getattr(entity, "tenant_id", None)
    if tenant_id is not None:
        return tenant_id
    project = getattr(entity, "project", None)
    if project is not None:
        return getattr(project, "tenant_id", None)
    return None


def _can_access_tenant(entity, actor):
    """Defense-in-depth: actor must be in same tenant as entity.

    Fail-closed: a missing tenant on either side denies access (superuser excepted).
    """
    if getattr(actor, "is_superuser", False):
        return True
    entity_tenant_id = _entity_tenant_id(entity)
    actor_tenant_id = getattr(actor, "tenant_id", None)
    if entity_tenant_id is None or actor_tenant_id is None:
        return False
    return entity_tenant_id == actor_tenant_id


def _actor_can_perform(actor, transition):
    if getattr(actor, "is_superuser", False):
        return True
    role = getattr(actor, "role", None)
    if not role:
        return False
    return role.code in transition.get("roles", [])


def _find_transition(wf, from_state, action):
    for t in wf.transitions:
        if t["from"] == from_state and t["action"] == action:
            return t
    return None


def transition(entity, action_code, actor, reason=""):
    """Execute a workflow transition atomically and race-safely.

    The entity row is reloaded under ``select_for_update()`` inside a single
    ``transaction.atomic()`` block, so validation always runs against the
    committed state; on PostgreSQL concurrent transitions serialize on the row
    lock (the second writer re-reads the new state and is rejected). The status
    update and the WorkflowLog insert commit or roll back together.
    """
    if not _can_access_tenant(entity, actor):
        raise WorkflowError("permission denied: entity is not in your tenant")

    entity_type = entity_type_for(entity)
    model = type(entity)

    with transaction.atomic():
        # Row-level lock (PostgreSQL). SQLite ignores FOR UPDATE, but
        # transaction.atomic() still makes status + log atomic there.
        try:
            locked = model._default_manager.select_for_update().get(pk=entity.pk)
        except model.DoesNotExist:
            raise WorkflowError("entity no longer exists")

        if not _can_access_tenant(locked, actor):
            raise WorkflowError("permission denied: entity is not in your tenant")

        tenant = getattr(locked, "tenant", None)
        wf = get_workflow(entity_type, tenant=tenant)
        if not wf:
            raise WorkflowError(f"No active workflow for '{entity_type}'")

        old_state = locked.status
        t = _find_transition(wf, old_state, action_code)
        if not t:
            raise WorkflowError(
                f"Action '{action_code}' is not valid from state '{old_state}'"
            )

        if not _actor_can_perform(actor, t):
            actor_role = getattr(getattr(actor, "role", None), "code", None)
            raise WorkflowError(
                f"Role '{actor_role}' is not allowed to perform '{action_code}'"
            )

        if t.get("requires_reason") and not reason:
            raise WorkflowError(f"Reason is required for action '{action_code}'")

        locked.status = t["to"]
        locked.save(update_fields=["status"])

        log = WorkflowLog.objects.create(
            workflow=wf,
            entity_type=entity_type,
            entity_id=str(locked.pk),
            from_state=old_state,
            to_state=t["to"],
            action=action_code,
            actor=actor,
            reason=reason,
        )

    # Committed: keep the caller's instance (reused by API serializers) in sync.
    entity.status = locked.status
    return log


def available_actions(entity, actor):
    if not _can_access_tenant(entity, actor):
        return []
    entity_type = entity_type_for(entity)
    tenant = getattr(entity, "tenant", None)
    wf = get_workflow(entity_type, tenant=tenant)
    if not wf:
        return []
    current_state = entity.status
    return [
        t["action"]
        for t in wf.transitions
        if t["from"] == current_state and _actor_can_perform(actor, t)
    ]


def next_state_preview(entity, actor):
    if not _can_access_tenant(entity, actor):
        return {}
    entity_type = entity_type_for(entity)
    tenant = getattr(entity, "tenant", None)
    wf = get_workflow(entity_type, tenant=tenant)
    if not wf:
        return {}
    current_state = entity.status
    preview = {}
    for t in wf.transitions:
        if t["from"] == current_state and _actor_can_perform(actor, t):
            preview[t["action"]] = t["to"]
    return preview