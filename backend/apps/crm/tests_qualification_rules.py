"""DEV-06: Qualification rule engine unit tests (models + pure service)."""
from copy import deepcopy
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from apps.crm.models import (
    InquirySite,
    PublicInquiry,
    QualificationAssessment,
    QualificationRuleSet,
)
from apps.crm.services.qualification import (
    DEFAULT_RULESET_CONFIG,
    assess_inquiry,
    create_ruleset_version,
    evaluate_inquiry,
    get_active_ruleset,
)
from core.models import Tenant


def make_config(**overrides):
    config = deepcopy(DEFAULT_RULESET_CONFIG)
    config.update(overrides)
    return config


class QualificationRuleEngineTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = Tenant.objects.create(code="Q1", name="Qualification Tenant")

    def make_inquiry(self, **overrides):
        data = {
            "tenant": self.tenant,
            "full_name": "Sara Ahmadi",
            "email": "sara@example.com",
            "phone": "09121112233",
            "company": "Solar Co",
            "title": "Aggregate 100kW",
            "description": "Initial request description",
            "capacity_per_unit_kw": Decimal("10.00"),
            "unit_count": 10,
            "total_capacity_kw": Decimal("100.00"),
            "site_count": 1,
            "province": "Tehran",
            "city": "Tehran",
            "province_distribution": {"Tehran": 10},
            "installation_type": "ground",
            "contract_type": "epc",
            "financing_type": "self",
            "consent_given": True,
            "consent_version": "v1.0",
            "consent_at": timezone.now(),
        }
        data.update(overrides)
        return PublicInquiry.objects.create(**data)

    def ruleset(self):
        return get_active_ruleset()

    # 1
    def test_seeded_default_ruleset_active(self):
        active = QualificationRuleSet.objects.filter(is_active=True)
        self.assertEqual(active.count(), 1)
        ruleset = active.first()
        self.assertEqual(ruleset.version, 1)
        self.assertEqual(ruleset.config["min_total_capacity_kw"], 10)
        self.assertEqual(ruleset.config["max_total_capacity_kw"], 10_000_000)
        self.assertEqual(ruleset.config["track"]["fast_max_complexity"], 35)
        self.assertEqual(
            ruleset.config["sla_hours"],
            {"high": 24, "medium": 72, "low": 168, "unassessed": 72},
        )
        self.assertEqual(ruleset.config["priority"]["tiers"], {"high": 70, "medium": 40})
        self.assertEqual(
            ruleset.config["complexity"]["tiers"], {"high": 60, "medium": 35}
        )

    # 2
    def test_get_active_ruleset_creates_default_when_table_empty(self):
        QualificationRuleSet.objects.all().delete()
        self.assertFalse(QualificationRuleSet.objects.exists())
        ruleset = get_active_ruleset()
        self.assertEqual(ruleset.version, 1)
        self.assertTrue(ruleset.is_active)
        self.assertEqual(ruleset.config, DEFAULT_RULESET_CONFIG)

    # 3
    def test_new_ruleset_version_deactivates_previous(self):
        v1 = self.ruleset()
        inquiry = self.make_inquiry()
        assessment, _, _ = assess_inquiry(inquiry, ruleset=v1)
        self.assertEqual(assessment.ruleset_version, 1)

        config = make_config()
        config["track"] = {"fast_max_complexity": 10}
        v2 = create_ruleset_version(config, actor=None, name="Tight fast track")
        self.assertEqual(v2.version, 2)
        v1.refresh_from_db()
        self.assertFalse(v1.is_active)
        self.assertTrue(v2.is_active)
        self.assertEqual(QualificationRuleSet.objects.filter(is_active=True).count(), 1)
        # Previously stored assessment keeps its own version snapshot.
        assessment.refresh_from_db()
        self.assertEqual(assessment.ruleset_version, 1)
        self.assertEqual(assessment.ruleset_id, v1.id)

        v3 = create_ruleset_version(make_config(), actor=None)
        self.assertEqual(v3.version, 3)
        v2.refresh_from_db()
        self.assertFalse(v2.is_active)

    # 4
    def test_aggregate_500_units_across_31_provinces_detailed_track(self):
        distribution = {f"Province {i:02d}": 16 for i in range(1, 32)}
        inquiry = self.make_inquiry(
            capacity_per_unit_kw=Decimal("5.00"),
            unit_count=500,
            total_capacity_kw=Decimal("2500.00"),
            site_count=31,
            province="Province 01",
            city="City 01",
            province_distribution=distribution,
            installation_type="ground",
            contract_type="epc",
            financing_type="self",
            description="500 x 5kW across 31 provinces",
        )
        result = evaluate_inquiry(inquiry, self.ruleset())
        self.assertEqual(result["eligibility_status"], "eligible")
        self.assertTrue(result["eligible"])
        self.assertEqual(result["complexity_tier"], "high")
        self.assertEqual(result["track"], "detailed")
        self.assertEqual(result["track_auto"], "detailed")
        self.assertTrue(result["requires_human_review"])
        self.assertEqual(result["complexity_breakdown"]["inputs"]["province_count"], 31)
        self.assertEqual(result["complexity_breakdown"]["inputs"]["site_count"], 31)
        self.assertEqual(result["priority_tier"], "high")
        self.assertGreaterEqual(result["complexity_score"], Decimal("60"))
        self.assertGreater(result["priority_score"], Decimal("70"))

    # 5
    def test_single_200kw_roof_is_fast_track(self):
        inquiry = self.make_inquiry(
            capacity_per_unit_kw=Decimal("200.00"),
            unit_count=1,
            total_capacity_kw=Decimal("200.00"),
            site_count=1,
            installation_type="roof",
            contract_type="epc",
            financing_type="self",
        )
        result = evaluate_inquiry(inquiry, self.ruleset())
        self.assertEqual(result["eligibility_status"], "eligible")
        self.assertEqual(result["complexity_tier"], "low")
        self.assertEqual(result["track"], "fast")
        self.assertFalse(result["requires_human_review"])
        self.assertLess(result["complexity_score"], Decimal("35"))

    # 6
    def test_min_capacity_hard_gate_failure(self):
        inquiry = self.make_inquiry(
            capacity_per_unit_kw=Decimal("5.00"),
            unit_count=1,
            total_capacity_kw=Decimal("5.00"),
            province_distribution={"Tehran": 1},
        )
        result = evaluate_inquiry(inquiry, self.ruleset())
        self.assertEqual(result["eligibility_status"], "ineligible")
        self.assertFalse(result["eligible"])
        gate = {g["code"]: g for g in result["gates"]}["min_capacity"]
        self.assertFalse(gate["passed"])
        self.assertEqual(gate["severity"], "hard")
        self.assertEqual(result["track"], "")
        self.assertEqual(result["track_reason"], "ineligible")

    # 7
    def test_max_capacity_and_aggregate_capacity_mismatch_hard_gates(self):
        cases = [
            (
                "max_capacity",
                {
                    "capacity_per_unit_kw": Decimal("10000001.00"),
                    "unit_count": 1,
                    "total_capacity_kw": Decimal("10000001.00"),
                },
            ),
            (
                "capacity_consistency",
                {
                    "capacity_per_unit_kw": Decimal("10.00"),
                    "unit_count": 5,
                    "total_capacity_kw": Decimal("100.00"),
                },
            ),
        ]
        for expected_code, overrides in cases:
            with self.subTest(expected_code):
                inquiry = self.make_inquiry(**overrides)
                result = evaluate_inquiry(inquiry, self.ruleset())
                self.assertEqual(result["eligibility_status"], "ineligible")
                gate = {g["code"]: g for g in result["gates"]}[expected_code]
                self.assertFalse(gate["passed"])
                self.assertEqual(gate["severity"], "hard")

    # 8
    def test_missing_consent_hard_gate(self):
        inquiry = self.make_inquiry(consent_given=False)
        result = evaluate_inquiry(inquiry, self.ruleset())
        self.assertEqual(result["eligibility_status"], "ineligible")
        gate = {g["code"]: g for g in result["gates"]}["consent"]
        self.assertFalse(gate["passed"])
        self.assertEqual(gate["severity"], "hard")

    # 9
    def test_supported_province_gate_only_when_restricted(self):
        inquiry = self.make_inquiry(
            province="Isfahan",
            city="Isfahan",
            province_distribution={"Isfahan": 10},
        )
        unrestricted = self.ruleset()
        self.assertEqual(evaluate_inquiry(inquiry, unrestricted)["eligibility_status"], "eligible")

        restricted_cfg = make_config(supported_provinces=["Tehran", "Fars"])
        restricted = QualificationRuleSet(version=99, config=restricted_cfg, is_active=False)
        result = evaluate_inquiry(inquiry, restricted)
        self.assertEqual(result["eligibility_status"], "ineligible")
        gate = {g["code"]: g for g in result["gates"]}["supported_province"]
        self.assertFalse(gate["passed"])
        self.assertIn("Isfahan", gate["message"])

        allowed_inquiry = self.make_inquiry(
            province="Tehran",
            city="Tehran",
            province_distribution={"Tehran": 10},
            title="Allowed Tehran",
        )
        allowed = evaluate_inquiry(allowed_inquiry, restricted)
        self.assertEqual(allowed["eligibility_status"], "eligible")

    # 10
    def test_missing_province_needs_information_not_ineligible(self):
        inquiry = self.make_inquiry(
            province="",
            city="",
            province_distribution={},
        )
        result = evaluate_inquiry(inquiry, self.ruleset())
        self.assertEqual(result["eligibility_status"], "needs_information")
        self.assertFalse(result["eligible"])
        self.assertIn("location", result["missing_fields"])
        gate = {g["code"]: g for g in result["gates"]}["location"]
        self.assertFalse(gate["passed"])
        self.assertEqual(gate["severity"], "missing")

    # 11
    def test_invalid_contact_needs_information(self):
        for email, phone in [("", "09121112233"), ("not-an-email", "09121112233"), ("a@b.com", "abc")]:
            with self.subTest(email=email, phone=phone):
                inquiry = self.make_inquiry(email=email, phone=phone, title=f"Contact {email}/{phone}")
                result = evaluate_inquiry(inquiry, self.ruleset())
                self.assertEqual(result["eligibility_status"], "needs_information")
                self.assertIn("contact", result["missing_fields"])
                gate = {g["code"]: g for g in result["gates"]}["contact"]
                self.assertFalse(gate["passed"])
                self.assertEqual(gate["severity"], "missing")

    # 12
    def test_detailed_mode_without_sites_needs_information(self):
        inquiry = self.make_inquiry(
            intake_mode="detailed",
            capacity_per_unit_kw=None,
            unit_count=1,
            total_capacity_kw=Decimal("100.00"),
            province="Tehran",
            city="Tehran",
            province_distribution={},
        )
        self.assertEqual(inquiry.sites.count(), 0)
        result = evaluate_inquiry(inquiry, self.ruleset())
        self.assertEqual(result["eligibility_status"], "needs_information")
        self.assertIn("detailed_sites", result["missing_fields"])
        self.assertIn("location", result["missing_fields"])
        gate = {g["code"]: g for g in result["gates"]}["detailed_sites"]
        self.assertFalse(gate["passed"])

    # 13
    def test_detailed_mode_per_site_complexity_rollup(self):
        inquiry = self.make_inquiry(
            intake_mode="detailed",
            capacity_per_unit_kw=None,
            unit_count=3,
            total_capacity_kw=Decimal("200.00"),
            site_count=2,
            province="",
            city="",
            province_distribution={},
            installation_type="roof",
            title="Detailed two-site mixed",
        )
        site_a = InquirySite.objects.create(
            inquiry=inquiry,
            name="Roof A",
            province="Tehran",
            city="Tehran",
            unit_count=1,
            capacity_per_unit_kw=Decimal("100.00"),
            installation_type="roof",
        )
        site_b = InquirySite.objects.create(
            inquiry=inquiry,
            name="Ground B",
            province="Isfahan",
            city="Isfahan",
            unit_count=2,
            capacity_per_unit_kw=Decimal("50.00"),
            installation_type="ground",
        )
        result = evaluate_inquiry(inquiry, self.ruleset())
        self.assertEqual(result["eligibility_status"], "eligible")
        inputs = result["complexity_breakdown"]["inputs"]
        self.assertEqual(inputs["site_count"], 2)
        self.assertEqual(inputs["province_count"], 2)
        self.assertEqual(inputs["installation_mix"], "mixed")
        per_site = result["complexity_breakdown"]["per_site"]
        self.assertEqual(len(per_site), 2)
        by_id = {row["site_id"]: row for row in per_site}
        self.assertEqual(set(by_id), {site_a.id, site_b.id})
        self.assertEqual(by_id[site_a.id]["capacity_kw"], "100.00")
        self.assertEqual(by_id[site_a.id]["installation_type"], "roof")
        self.assertEqual(by_id[site_b.id]["capacity_kw"], "100.00")
        self.assertEqual(by_id[site_b.id]["installation_type"], "ground")
        self.assertEqual(by_id[site_b.id]["unit_count"], 2)

    # 14
    def test_priority_breakdown_contributions_and_weight_normalization(self):
        inquiry = self.make_inquiry()
        result = evaluate_inquiry(inquiry, self.ruleset())
        self.assertEqual(result["priority_score"], Decimal("64.00"))
        self.assertEqual(result["priority_tier"], "medium")
        breakdown = result["priority_breakdown"]
        components = breakdown["components"]
        self.assertEqual(
            set(components),
            {"scale", "financing", "contract", "company", "readiness", "installation", "source"},
        )
        self.assertEqual(Decimal(breakdown["total_weight"]), Decimal("100"))
        self.assertEqual(Decimal(components["scale"]["raw"]), Decimal("20"))
        self.assertEqual(Decimal(components["scale"]["contribution"]), Decimal("6.00"))
        self.assertEqual(Decimal(components["financing"]["contribution"]), Decimal("15.00"))
        total = sum(Decimal(item["contribution"]) for item in components.values())
        self.assertEqual(total, Decimal("64.00"))

        doubled = deepcopy(DEFAULT_RULESET_CONFIG)
        for key in doubled["priority"]["weights"]:
            doubled["priority"]["weights"][key] *= 2
        ruleset = QualificationRuleSet(version=98, config=doubled, is_active=False)
        normalized = evaluate_inquiry(inquiry, ruleset)
        self.assertEqual(normalized["priority_score"], Decimal("64.00"))
        self.assertEqual(Decimal(normalized["priority_breakdown"]["total_weight"]), Decimal("200"))
        self.assertEqual(normalized["priority_tier"], "medium")

    # 15
    def test_ruleset_v2_changes_scores_and_reassessment_uses_latest(self):
        inquiry = self.make_inquiry()
        v1 = self.ruleset()
        first = evaluate_inquiry(inquiry, v1)
        assessment_v1, _, _ = assess_inquiry(inquiry, ruleset=v1)
        self.assertEqual(assessment_v1.priority_score, first["priority_score"])

        tight = deepcopy(DEFAULT_RULESET_CONFIG)
        tight["min_total_capacity_kw"] = 500
        tight["priority"]["weights"] = {"scale": 100}
        v2 = create_ruleset_version(tight, actor=None, name="Tight v2")
        self.assertEqual(v2.version, 2)

        # Reassessment without explicit ruleset picks up the active v2.
        assessment_v2, locked, _ = assess_inquiry(inquiry)
        self.assertEqual(assessment_v2.ruleset_version, 2)
        self.assertEqual(assessment_v2.ruleset_id, v2.id)
        self.assertEqual(assessment_v2.eligibility_status, "ineligible")
        self.assertNotEqual(assessment_v2.priority_score, assessment_v1.priority_score)
        self.assertEqual(assessment_v2.priority_score, Decimal("20.00"))
        self.assertEqual(locked.ruleset_version, 2)
        self.assertEqual(locked.qualification_status, "ineligible")
        self.assertEqual(locked.priority_score, Decimal("20.00"))

        # Old assessment row is immutable history.
        assessment_v1.refresh_from_db()
        self.assertEqual(assessment_v1.ruleset_version, 1)
        self.assertEqual(assessment_v1.eligibility_status, "eligible")
        self.assertEqual(assessment_v1.priority_score, first["priority_score"])
        self.assertEqual(
            list(inquiry.assessments.values_list("ruleset_version", flat=True)),
            [2, 1],
        )
        self.assertEqual(
            QualificationAssessment.objects.filter(inquiry=inquiry).count(), 2
        )
