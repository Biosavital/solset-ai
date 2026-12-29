from django.test import TestCase

from apps.workflow.models import Workflow, WorkflowLog
from apps.workflow.services import (
    transition,
    available_actions,
    next_state_preview,
    get_workflow,
    WorkflowError,
)
from core.models import Tenant, Role, User, Client
from apps.projects.models import Project


class WorkflowServiceTests(TestCase):
    def setUp(self):
        self.tenant = Tenant.objects.create(code="T1", name="T1")

        self.role_planner, _ = Role.objects.update_or_create(
            tenant=self.tenant, code="planner", defaults={"name": "Planner"},
        )
        self.role_pm, _ = Role.objects.update_or_create(
            tenant=self.tenant, code="project_manager", defaults={"name": "PM"},
        )
        self.role_pmo, _ = Role.objects.update_or_create(
            tenant=self.tenant, code="pmo", defaults={"name": "PMO"},
        )

        self.planner = self._mk("p@t.local", "p", self.role_planner)
        self.pm = self._mk("pm@t.local", "pm", self.role_pm)
        self.pmo = self._mk("pmo@t.local", "pmo", self.role_pmo)
        self.superuser = self._mk("s@t.local", "s", None, superuser=True)

        self.client_obj = Client.objects.create(
            tenant=self.tenant,
            full_name="Client Contact",
            company_name="Client Co",
            email="client@t.local",
        )

        self.project = Project.objects.create(
            tenant=self.tenant,
            code="P1",
            name="Test Project",
            client=self.client_obj,
            created_by=self.planner,
        )

        Workflow.objects.create(
            code="project_approval",
            name="Project approval",
            entity_type="project",
            initial_state="draft",
            states=[
                {"code": "draft", "label": "Draft", "is_final": False},
                {"code": "pending_pm", "label": "Pending PM", "is_final": False},
                {"code": "pending_pmo", "label": "Pending PMO", "is_final": False},
                {"code": "approved", "label": "Approved", "is_final": False},
                {"code": "published", "label": "Published", "is_final": True},
            ],
            transitions=[
                {"from": "draft", "to": "pending_pm", "action": "submit",
                 "roles": ["planner"], "requires_reason": False},
                {"from": "pending_pm", "to": "pending_pmo", "action": "approve_pm",
                 "roles": ["project_manager"], "requires_reason": False},
                {"from": "pending_pm", "to": "draft", "action": "reject_pm",
                 "roles": ["project_manager"], "requires_reason": True},
                {"from": "pending_pmo", "to": "approved", "action": "approve_pmo",
                 "roles": ["pmo"], "requires_reason": False},
            ],
        )

    def _mk(self, email, username, role=None, superuser=False):
        u = User(
            email=email, username=username, tenant=self.tenant, role=role,
            is_superuser=superuser, is_staff=superuser,
        )
        u.set_password("x")
        u.save()
        return u

    def test_get_workflow_global_fallback(self):
        wf = get_workflow("project", tenant=self.tenant)
        self.assertEqual(wf.code, "project_approval")

    def test_transition_submit_by_planner(self):
        log = transition(self.project, "submit", self.planner)
        self.assertEqual(self.project.status, "pending_pm")
        self.assertEqual(log.from_state, "draft")
        self.assertEqual(log.to_state, "pending_pm")
        self.assertEqual(log.action, "submit")
        self.assertEqual(log.actor_id, self.planner.id)

    def test_transition_invalid_action(self):
        with self.assertRaises(WorkflowError):
            transition(self.project, "approve_pm", self.pm)

    def test_transition_wrong_role(self):
        with self.assertRaises(WorkflowError):
            transition(self.project, "submit", self.pm)

    def test_transition_superuser_always_allowed(self):
        transition(self.project, "submit", self.superuser)
        self.assertEqual(self.project.status, "pending_pm")

    def test_transition_requires_reason(self):
        transition(self.project, "submit", self.planner)
        with self.assertRaises(WorkflowError):
            transition(self.project, "reject_pm", self.pm)
        log = transition(self.project, "reject_pm", self.pm, reason="Need more detail")
        self.assertEqual(self.project.status, "draft")
        self.assertEqual(log.reason, "Need more detail")

    def test_available_actions_planner_draft(self):
        actions = available_actions(self.project, self.planner)
        self.assertEqual(actions, ["submit"])

    def test_available_actions_pm_draft(self):
        actions = available_actions(self.project, self.pm)
        self.assertEqual(actions, [])

    def test_available_actions_pm_pending_pm(self):
        transition(self.project, "submit", self.planner)
        actions = available_actions(self.project, self.pm)
        self.assertEqual(sorted(actions), ["approve_pm", "reject_pm"])

    def test_next_state_preview(self):
        transition(self.project, "submit", self.planner)
        preview = next_state_preview(self.project, self.pm)
        self.assertEqual(preview["approve_pm"], "pending_pmo")
        self.assertEqual(preview["reject_pm"], "draft")

    def test_full_flow(self):
        transition(self.project, "submit", self.planner)
        self.assertEqual(self.project.status, "pending_pm")
        transition(self.project, "approve_pm", self.pm)
        self.assertEqual(self.project.status, "pending_pmo")
        transition(self.project, "approve_pmo", self.pmo)
        self.assertEqual(self.project.status, "approved")