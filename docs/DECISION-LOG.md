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


---

## ADR-025 — Engineering Assessment, Versioned Reports & Attachments (DEV-07a)

- **Status:** Accepted (DEV-07a, 2026-12-31)
- **Context:** Beta needs a human-owned engineering assessment record for inquiries, leads and projects, with checklist/inputs/assumptions, drawings/photos/documents, versioned technical reports, explicit approval and publication, and referral of out-of-rule cases. Engineering calculations remain human work in Beta; the platform must never issue an automatic engineering decision, auto-approve, or expose uploaded files publicly.
- **Decision:**
  - New `apps.engineering` app (added to `INSTALLED_APPS`, routed at `/api/engineering/`).
  - `EngineeringAssessment` stores tenant, nullable anchors (`inquiry`, `lead`, `project`) with a DB CheckConstraint requiring at least one, optional `site`, title, scope, capacity snapshot, JSON `checklist`/`inputs`, assumptions, responsible engineer, assigned approver, escalation fields (`escalated_to`, `escalation_reason`, `escalated_by`, `escalated_at`), creator and timestamps. Tenant/user consistency and distinct engineer/approver are validated in `clean()` and serializers.
  - `EngineeringReportVersion` stores immutable-on-submit snapshots of assumptions/inputs/checklist, summary, optional PDF/DOCX file with original filename, change note, and explicit actor/time fields for submit, approve, reject, publish. Unique `(assessment, version)`; partial unique published report per assessment; DB CheckConstraints require approver fields for `approved`/`published`/`superseded` and publisher fields for `published`/`superseded`.
  - `EngineeringAttachment` is a dedicated model (not `projects.Document`) for drawing/photo/document/other files with kind, description, uploader and timestamp; deleting an assessment cascades metadata and stored files are removed on attachment deletion.
  - All state changes go through `apps/engineering/services.py` inside `transaction.atomic()` with `select_for_update()`: `create_report_version`, `submit_report`, `approve_report`, `reject_report`, `publish_report`, `escalate_assessment`. Serializers expose status/decision/actor fields and escalation fields as read-only; there is no signal or automatic transition. Every transition writes `core.audit.log_audit`.
  - Report lifecycle: create draft (next version) -> submit (responsible engineer + distinct valid approver with role CTO/project_director/pmo + summary or file) -> approve or reject (only designated approver with an approver role; responsible engineer can never self-approve; superuser bypass; reject requires a note) -> publish (only approver roles; only from approved; previous published version becomes `superseded`).
  - Permissions: read = same-tenant internal user with `can_view_all_projects`; write = create/edit project flags or `design_engineer`; portal `client`, missing tenant/role and anonymous requests are denied. `GET /api/engineering/members/` provides active same-tenant internal users for selectors (excluding clients).
  - Authenticated downloads only: `GET /api/engineering/report-versions/{id}/download/` and `/attachments/{id}/download/` stream `FileResponse` after tenant/permission checks and audit; `/media/` remains unserved and no media URL is exposed in API payloads.
  - Upload validation: reports accept PDF/DOCX, attachments accept PDF/DOC/XLSX/XLS/PNG/JPG/JPEG, max 10 MB. Files are stored under `MEDIA_ROOT/engineering/...`.
  - Frontend: `EngineeringPage` (list/filter/create), `EngineeringDetailPage` (detail, checklist/inputs/assumptions, report version cards, create draft, submit/approve/reject/publish actions, attachment upload/download/delete, escalation, browser print-to-PDF report view), nav under Business with Wrench icon, and small read-only linked-assessment panels in inquiry and lead detail pages.
  - Database migration `engineering.0001_initial` is reversible (`zero -> 0001 -> zero -> 0001`).
  - Workflow app, Lead fields, Payment/Ticket/MeetingRequest/Document/Program/Package/Site, and existing tests are untouched.
- **Consequences:** Engineering assessments can be linked to pre-contract and post-contract anchors without duplicating CRM/project data. Report versions are reproducible snapshots with auditable approval/publish history. Beta has no server-side PDF generator or automatic engineering calculation; the browser print dialog produces PDF, and manual reports may be uploaded. Multi-step approval, delegation, SoD policy engine, Proposal/Contract (DEV-07b), and advanced engineering calculation tools remain deferred.
