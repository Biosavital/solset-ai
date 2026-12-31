---
id: XCT-004
title: Decision Log (ADR)
category: cross-cutting
version: 0.1
status: draft
owner: architecture-team
created: 2026-12-22
updated: 2026-12-22
related: [STR-001, ARC-022, ARC-023]
tags: [adr, decisions]
---

# Decision Log — Architecture Decision Records

> ثبت تصمیم‌های کلیدی پروژه از فاز ۰ تاکنون. هر تصمیم با فرمت ADR.

## قالب ADR

---

## ADR-023 — Site Ownership (pre-Program flexibility)

- **Status:** Accepted (DEV-05, 2026-12-30)
- **Context:** Canonical `Site` lives in `apps.projects` (ADR-019) and `Program` is project-level/post-contract (ADR-020). Opportunities need canonical site locations before a Project/Program exists so the portfolio map can show Lead-linked sites.
- **Decision:**
  - `Site.lead` is nullable FK to `crm.Lead` (SET_NULL).
  - `Site.program` is nullable FK to `projects.Program` (SET_NULL).
  - A `CheckConstraint` (`site_requires_lead_or_program`) requires at least one of `lead` or `program` to be set.
  - A Site may therefore exist pre-Program (Lead-only, e.g. materialized from a converted public inquiry) or post-Program (attached to a Program/Package).
  - `Site.source_inquiry_site` is a nullable OneToOne to `crm.InquirySite` for audit and idempotent materialization; `InquirySite` remains intake-only and is never renamed/deleted.
- **Consequences:** Opportunity sites are canonical immediately after Lead conversion; `adopt_lead_sites` bridges Lead-linked Sites into a project Program and auto-groups Packages by province. Tenant consistency is enforced in model `clean()` and API validation. Hard deletion of Sites is not exposed; use `status="cancelled"`.


---

## ADR-024 ? Qualification rules, assessment history & SLA (DEV-06)

- **Status:** Accepted (DEV-06, 2026-12-31)
- **Context:** Public inquiries (CRM-09..14) need deterministic, auditable qualification: eligibility hard gates, weighted priority, complexity, fast/detailed track selection with human referral, awaiting-information handling without auto-rejection, and owner SLA/overdue tracking.
- **Decision:**
  - Qualification logic is pure and lives in `apps/crm/services/qualification.py`; views only orchestrate.
  - Rules are global, immutable, versioned rows in `QualificationRuleSet` (`version`, `config` JSON, `is_active`; partial unique constraint allows one active ruleset). Creating a new version deactivates the previous one atomically; the default v1 is seeded by data migration `crm.0011`.
  - Each assessment run creates an immutable `QualificationAssessment` history row (ruleset version, gates, missing fields, priority/complexity score + tier + breakdown, track auto/final/reason, human-review flag, notes, assessor).
  - `PublicInquiry` stores a cached snapshot of the latest assessment (status/scores/tiers/track/ruleset_version/assessed_by/at) for list filters, funnel aggregation and SLA; history is never mutated.
  - Eligibility gates are classified `hard` (consent, capacity bounds, capacity consistency, optional supported provinces) or `missing` (valid contact, location, detailed sites). Any hard failure ? `ineligible` (human triage, never auto-rejected/spammed); any missing info ? `needs_information` and status moves to the existing `awaiting_info` (when currently `new`/`triaged`); eligible ? `triaged`. No new status is added to `PublicInquiry.Status`.
  - Track is derived (fast when complexity tier low and score ? `fast_max_complexity`, otherwise detailed); eligible assessments may be overridden manually (`track_override`) by an authorized user and the override is audited.
  - Owner SLA uses existing `assigned_to` plus `assigned_at`, `sla_due_at`, `awaiting_info_at`. SLA hours derive from priority tier in the active ruleset (`24/72/168`, `unassessed=72`). Overdue is derived (past `sla_due_at`, assigned, not closed/awaiting info). No scheduler exists in DEV-06, so reminders are surfaced as derived overdue/due-soon indicators, filters and dashboard KPIs.
  - Funnel stages are cumulative proxies until DEV-07 introduces Proposal/Contract: requested (not rejected/spam), assessed (`qualification_status=eligible`), proposed (converted lead not lost), contracted (converted lead has `contract_number`).
  - Existing `Lead` fields, `InquirySite`, workflow app, payments, tickets, meetings, documents, programs/packages/sites are untouched; migration `0010`/`0011` is reversible.
- **Consequences:** Every assessment is reproducible from the ruleset version stored on the row; thresholds and weights are tunable by creating a new ruleset version without code changes. `POST /api/crm/inquiries/{id}/convert/` semantics stay unchanged and existing DEV-04 tests remain green. Tenant-specific rule overrides and scheduled notifications remain explicitly deferred.
