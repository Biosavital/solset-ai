"""
DEPRECATED: Use apps.workflow.services instead.

Kept for backward compatibility only (legacy code / tests may import).
New code MUST use apps.workflow.services.
"""
"""
Workflow state machine for Project.

States: draft -> pending_pm -> pending_pmo -> approved -> published
Roles:  planner, project_manager, pmo

Reject: any approver returns to draft + reason + log.
"""
from django.db import transaction
from django.utils import timezone

from apps.projects.models import Project, ProjectWorkflowLog


class WorkflowError(Exception):
    """Raised when a workflow transition is not allowed."""


# action -> (from_state, to_state, required_role_code)
ACTION_MAP = {
    ProjectWorkflowLog.Action.SUBMIT: (
        Project.Status.DRAFT,
        Project.Status.PENDING_PM,
        "planner",
    ),
    ProjectWorkflowLog.Action.APPROVE_PM: (
        Project.Status.PENDING_PM,
        Project.Status.PENDING_PMO,
        "project_manager",
    ),
    ProjectWorkflowLog.Action.REJECT_PM: (
        Project.Status.PENDING_PM,
        Project.Status.DRAFT,
        "project_manager",
    ),
    ProjectWorkflowLog.Action.APPROVE_PMO: (
        Project.Status.PENDING_PMO,
        Project.Status.APPROVED,
        "pmo",
    ),
    ProjectWorkflowLog.Action.REJECT_PMO: (
        Project.Status.PENDING_PMO,
        Project.Status.DRAFT,
        "pmo",
    ),
    ProjectWorkflowLog.Action.PUBLISH: (
        Project.Status.APPROVED,
        Project.Status.PUBLISHED,
        "pmo",
    ),
}

# action -> allowed role codes (aligned with apps.projects.permissions)
ACTION_ROLE_CODES = {
    ProjectWorkflowLog.Action.SUBMIT: {"planner", "CTO", "ceo"},
    ProjectWorkflowLog.Action.APPROVE_PM: {"project_manager", "project_director", "CTO", "ceo"},
    ProjectWorkflowLog.Action.REJECT_PM: {"project_manager", "project_director", "CTO", "ceo"},
    ProjectWorkflowLog.Action.APPROVE_PMO: {"pmo", "CTO", "ceo"},
    ProjectWorkflowLog.Action.REJECT_PMO: {"pmo", "CTO", "ceo"},
    ProjectWorkflowLog.Action.PUBLISH: {"pmo", "CTO", "ceo"},
}

# state -> list of available actions from that state
ACTIONS_BY_STATE = {}
for _action, (_from, _to, _role) in ACTION_MAP.items():
    ACTIONS_BY_STATE.setdefault(_from, []).append(_action)


def _user_role_code(user):
    if not getattr(user, "is_authenticated", False):
        return None
    role = getattr(user, "role", None)
    return getattr(role, "code", None) if role else None


def _user_tenant_code(user):
    tenant = getattr(user, "tenant", None)
    return getattr(tenant, "code", None) if tenant else None


def _check_role(user, required_code, action=None):
    if getattr(user, "is_superuser", False):
        return
    code = _user_role_code(user)
    allowed = ACTION_ROLE_CODES.get(action) if action is not None else None
    if allowed is not None:
        if code not in allowed:
            raise WorkflowError(
                f"permission denied: one of {sorted(allowed)} required (you have '{code}')"
            )
        return
    if code != required_code:
        raise WorkflowError(
            f"permission denied: role '{required_code}' required (you have '{code}')"
        )


def _check_tenant(project, user):
    if not user.is_superuser:
        if project.tenant_id != getattr(user, "tenant_id", None):
            raise WorkflowError("permission denied: project is not in your tenant")


def transition(project, action, actor, reason=""):
    """
    Execute a workflow transition.

    Args:
        project: Project instance
        action: one of ProjectWorkflowLog.Action
        actor: User instance
        reason: optional text (required for reject_*)

    Returns:
        ProjectWorkflowLog instance

    Raises:
        WorkflowError if not allowed
    """
    if action not in ACTION_MAP:
        raise WorkflowError(f"unknown action: {action}")

    expected_from, to_state, required_role = ACTION_MAP[action]

    if project.status != expected_from:
        raise WorkflowError(
            f"invalid state: '{project.status}' (expected '{expected_from}')"
        )

    _check_tenant(project, actor)
    _check_role(actor, required_role, action=action)

    if action in (ProjectWorkflowLog.Action.REJECT_PM, ProjectWorkflowLog.Action.REJECT_PMO):
        if not (reason or "").strip():
            raise WorkflowError("reject requires a reason")

    with transaction.atomic():
        from_state = project.status
        project.status = to_state
        project.save(update_fields=["status", "updated_at"])

        log = ProjectWorkflowLog.objects.create(
            project=project,
            action=action,
            from_state=from_state,
            to_state=to_state,
            actor=actor,
            reason=(reason or "").strip(),
        )

    return log


def available_actions(project, user):
    """Return list of action codes this user can apply on this project right now."""
    if not getattr(user, "is_authenticated", False):
        return []
    if not getattr(user, "is_superuser", False):
        if project.tenant_id != getattr(user, "tenant_id", None):
            return []
    actions = ACTIONS_BY_STATE.get(project.status, [])
    if getattr(user, "is_superuser", False):
        return list(actions)
    allowed = []
    for a in actions:
        if _user_role_code(user) in ACTION_ROLE_CODES.get(a, set()):
            allowed.append(a)
    return allowed


def next_state_preview(project, user):
    """List of (action, label, to_state) tuples for UI."""
    result = []
    for a in available_actions(project, user):
        _, to_state, _ = ACTION_MAP[a]
        label = ProjectWorkflowLog.Action(a).label
        result.append({
            "action": a,
            "label": label,
            "to_state": to_state,
        })
    return result