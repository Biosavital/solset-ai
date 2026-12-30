"""R0-11: Meeting request workflow transition tests."""
from unittest.mock import patch

from django.db import DatabaseError
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.projects.models import Project, MeetingRequest
from apps.workflow.models import WorkflowLog
from core.models import Client, Role, Tenant, User


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class MeetingWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = Tenant.objects.create(code="MW-T1", name="Meeting Workflow T1")
        cls.other_tenant = Tenant.objects.create(code="MW-T2", name="Meeting Workflow T2")

        cls.planner_role = Role.objects.get(tenant=cls.tenant, code="planner")
        cls.pm_role = Role.objects.get(tenant=cls.tenant, code="project_manager")
        cls.accountant_role = Role.objects.get(tenant=cls.tenant, code="accountant")
        cls.other_pm_role = Role.objects.get(tenant=cls.other_tenant, code="project_manager")

        cls.planner = User.objects.create_user(
            username="mw-planner", email="mw-planner@test.local", password="x",
            tenant=cls.tenant, role=cls.planner_role,
        )
        cls.pm = User.objects.create_user(
            username="mw-pm", email="mw-pm@test.local", password="x",
            tenant=cls.tenant, role=cls.pm_role,
        )
        cls.accountant = User.objects.create_user(
            username="mw-acc", email="mw-acc@test.local", password="x",
            tenant=cls.tenant, role=cls.accountant_role,
        )
        cls.other_pm = User.objects.create_user(
            username="mw-other-pm", email="mw-other-pm@test.local", password="x",
            tenant=cls.other_tenant, role=cls.other_pm_role,
        )

        cls.client_obj = Client.objects.create(
            tenant=cls.tenant, full_name="Client", company_name="Client Co",
            email="mw-client@test.local",
        )
        cls.other_client = Client.objects.create(
            tenant=cls.other_tenant, full_name="Other Client", company_name="Other Co",
            email="mw-other-client@test.local",
        )
        cls.project = Project.objects.create(
            tenant=cls.tenant, code="MW-P1", name="Meeting Project",
            client=cls.client_obj, created_by=cls.pm,
            status=Project.Status.PUBLISHED,
        )
        cls.other_project = Project.objects.create(
            tenant=cls.other_tenant, code="MW-P2", name="Other Project",
            client=cls.other_client, created_by=cls.other_pm,
            status=Project.Status.PUBLISHED,
        )

    def setUp(self):
        self.meeting = MeetingRequest.objects.create(
            project=self.project, requested_by=self.planner,
            proposed_date="2026-12-31T10:00:00Z", purpose="Kickoff",
        )

    def api(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    def test_approve_via_transition_sets_response_metadata_and_log(self):
        r = self.api(self.pm).post(
            f"/api/meeting-requests/{self.meeting.id}/transition/",
            {"action": "approve", "response_note": "Approved note"},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIn("log", r.json())
        self.assertEqual(r.json()["meeting_request"]["status"], "approved")

        self.meeting.refresh_from_db()
        self.assertEqual(self.meeting.status, MeetingRequest.Status.APPROVED)
        self.assertEqual(self.meeting.response_note, "Approved note")
        self.assertEqual(self.meeting.responded_by_id, self.pm.id)
        self.assertIsNotNone(self.meeting.responded_at)

        log = WorkflowLog.objects.get(
            entity_type="meeting", entity_id=str(self.meeting.id)
        )
        self.assertEqual(log.action, "approve")
        self.assertEqual(log.from_state, "pending")
        self.assertEqual(log.to_state, "approved")
        self.assertEqual(log.actor_id, self.pm.id)

    def test_reject_with_reason_sets_response_metadata_and_log(self):
        r = self.api(self.pm).post(
            f"/api/meeting-requests/{self.meeting.id}/transition/",
            {"action": "reject", "reason": "Conflict", "response_note": "Conflict"},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.content)
        self.meeting.refresh_from_db()
        self.assertEqual(self.meeting.status, MeetingRequest.Status.REJECTED)
        self.assertEqual(self.meeting.response_note, "Conflict")
        self.assertEqual(self.meeting.responded_by_id, self.pm.id)
        self.assertIsNotNone(self.meeting.responded_at)

        log = WorkflowLog.objects.get(
            entity_type="meeting", entity_id=str(self.meeting.id)
        )
        self.assertEqual(log.action, "reject")
        self.assertEqual(log.reason, "Conflict")

    def test_reject_without_reason_returns_400_and_changes_nothing(self):
        r = self.api(self.pm).post(
            f"/api/meeting-requests/{self.meeting.id}/transition/",
            {"action": "reject", "response_note": "No reason"},
            format="json",
        )
        self.assertEqual(r.status_code, 400)
        self.assertIn("Reason is required", r.json()["detail"])
        self.meeting.refresh_from_db()
        self.assertEqual(self.meeting.status, MeetingRequest.Status.PENDING)
        self.assertEqual(self.meeting.response_note, "")
        self.assertIsNone(self.meeting.responded_by_id)
        self.assertEqual(WorkflowLog.objects.count(), 0)

    def test_transition_on_non_pending_meeting_returns_400(self):
        first = self.api(self.pm).post(
            f"/api/meeting-requests/{self.meeting.id}/transition/",
            {"action": "approve"}, format="json",
        )
        self.assertEqual(first.status_code, 200, first.content)

        second = self.api(self.pm).post(
            f"/api/meeting-requests/{self.meeting.id}/transition/",
            {"action": "approve"}, format="json",
        )
        self.assertEqual(second.status_code, 400)
        self.meeting.refresh_from_db()
        self.assertEqual(self.meeting.status, MeetingRequest.Status.APPROVED)
        self.assertEqual(
            WorkflowLog.objects.filter(
                entity_type="meeting", entity_id=str(self.meeting.id)
            ).count(),
            1,
        )

    def test_forbidden_role_returns_400_and_changes_nothing(self):
        r = self.api(self.accountant).post(
            f"/api/meeting-requests/{self.meeting.id}/transition/",
            {"action": "approve", "response_note": "Not allowed"},
            format="json",
        )
        self.assertEqual(r.status_code, 400)
        self.meeting.refresh_from_db()
        self.assertEqual(self.meeting.status, MeetingRequest.Status.PENDING)
        self.assertEqual(self.meeting.response_note, "")
        self.assertEqual(WorkflowLog.objects.count(), 0)

    def test_legacy_respond_route_removed(self):
        r = self.api(self.pm).post(
            f"/api/meeting-requests/{self.meeting.id}/respond/",
            {"status": "approved", "response_note": "Legacy"},
            format="json",
        )
        self.assertEqual(r.status_code, 404)
        self.meeting.refresh_from_db()
        self.assertEqual(self.meeting.status, MeetingRequest.Status.PENDING)
        self.assertEqual(WorkflowLog.objects.count(), 0)

    def test_cross_tenant_transition_returns_404(self):
        r = self.api(self.other_pm).post(
            f"/api/meeting-requests/{self.meeting.id}/transition/",
            {"action": "approve"}, format="json",
        )
        self.assertEqual(r.status_code, 404)
        self.meeting.refresh_from_db()
        self.assertEqual(self.meeting.status, MeetingRequest.Status.PENDING)
        self.assertEqual(WorkflowLog.objects.count(), 0)

    def test_metadata_save_failure_rolls_back_status_and_log(self):
        original_save = MeetingRequest.save
        calls = {"count": 0}

        def flaky_save(instance, *args, **kwargs):
            calls["count"] += 1
            if calls["count"] == 2:
                raise DatabaseError("metadata save failed")
            return original_save(instance, *args, **kwargs)

        with patch.object(MeetingRequest, "save", flaky_save):
            with self.assertRaises(DatabaseError):
                self.api(self.pm).post(
                    f"/api/meeting-requests/{self.meeting.id}/transition/",
                    {"action": "approve", "response_note": "Boom"},
                    format="json",
                )

        self.assertEqual(calls["count"], 2)
        self.meeting.refresh_from_db()
        self.assertEqual(self.meeting.status, MeetingRequest.Status.PENDING)
        self.assertEqual(self.meeting.response_note, "")
        self.assertIsNone(self.meeting.responded_by_id)
        self.assertEqual(WorkflowLog.objects.count(), 0)

    def test_available_actions_reflect_state_and_role(self):
        pending = self.api(self.pm).get(
            f"/api/meeting-requests/{self.meeting.id}/available-actions/"
        )
        self.assertEqual(pending.status_code, 200)
        self.assertEqual(set(pending.json()["actions"]), {"approve", "reject"})
        self.assertEqual(pending.json()["preview"]["approve"], "approved")

        forbidden = self.api(self.accountant).get(
            f"/api/meeting-requests/{self.meeting.id}/available-actions/"
        )
        self.assertEqual(forbidden.status_code, 200)
        self.assertEqual(forbidden.json()["actions"], [])

        self.api(self.pm).post(
            f"/api/meeting-requests/{self.meeting.id}/transition/",
            {"action": "approve"}, format="json",
        )
        done = self.api(self.pm).get(
            f"/api/meeting-requests/{self.meeting.id}/available-actions/"
        )
        self.assertEqual(done.status_code, 200)
        self.assertEqual(done.json()["actions"], [])
