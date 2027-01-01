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

---

## ADR-026 ? Commercial module ? proposals, contracts, packages, sites (DEV-07b)

- **Status:** Accepted (DEV-07b, 2027-01-01)
- **Context:** Beta needs a commercial pipeline from inquiry/lead/project to priced proposals, versioned negotiation, explicit approval and contracts with package/site snapshots. The module must stay separate from Engineering (DEV-07a) and from the Lead model, respect tenant isolation, and remain auditable and reversible.
- **Decision:**
  - New `apps.commercial` app (added to `INSTALLED_APPS`, routed at `/api/commercial/`), parallel to `apps.engineering`.
  - `Proposal` anchors on nullable FKs `inquiry` (`crm.PublicInquiry`), `lead` (`crm.Lead`) and `project` (`projects.Project`). A DB `CheckConstraint` (`commercial_proposal_requires_anchor`) requires at least one anchor. Tenant and creator/acceptor tenant consistency are validated in `clean()` and services.
  - `ProposalVersion` belongs to a proposal (`related_name="versions"`), unique `(proposal, version_no)`, stores title, scope summary, JSON `line_items`, non-negative `total_amount`, `currency` with choices `IRT`/`USD`/`EUR` (default `IRT`), payment terms, optional validity date, status (`draft`/`submitted`/`accepted`/`rejected`), explicit submit/decision actor and timestamp fields, and decision note. Versions are immutable after submit through the service guards (no API update endpoint); a new version may only be added while the proposal is `draft` or `rejected`.
  - `Approval` uses explicit nullable FKs to `ProposalVersion` and `Contract` (no generic content type) with a DB `CheckConstraint` (`commercial_approval_requires_target`) requiring at least one target, a `decision` (`approved`/`rejected`), deciding user, timestamp and note. Approvals are read-only through the API.
  - `Contract` has a nullable `OneToOneField` to `Proposal` (`on_delete=PROTECT`), unique `contract_number` in the format `CN-{tenant_slug}-{YYYY}-{seq}` (per tenant per year, zero-padded 4 digits), status (`draft`/`active`/`signed`/`closed`/`cancelled`), manual `signed_at`, effective dates, total, currency, creator and notes. Number allocation runs inside the service transaction with a tenant row lock (`select_for_update`, no-op on SQLite) and max+1 over the tenant/year prefix.
  - `ContractPackage` and `ContractSite` keep optional FKs to `projects.Package` / `projects.Site` (`SET_NULL`) plus snapshot columns (`name`, `quantity`, `unit_price`, `total`, `notes` for packages; `name`, `address`, `capacity_kw`, `notes` for sites). Snapshots are the source of truth; the FKs are conveniences and cross-tenant links are rejected.
  - All state changes go through `apps/commercial/services/__init__.py` inside `transaction.atomic()` with `select_for_update` where state is locked: `generate_contract_number`, `create_proposal` (creates version 1), `add_proposal_version`, `submit_proposal_version`, `decide_proposal_version`, `create_contract`, `transition_contract`, `add/update/remove_contract_package`, `add/update/remove_contract_site`, plus `update_contract_package` / `update_contract_site` for package/site editing. Every mutation writes `core.audit.log_audit` with actor and payload; guards raise DRF `ValidationError` with an English key and Persian message.
  - Proposal lifecycle: `create_proposal` -> `draft`; `add_proposal_version` only for `draft`/`rejected`; `submit_proposal_version` only for a `draft` version and flips the proposal to `submitted`; `decide_proposal_version` only for a `submitted` version, decision `approved`/`rejected`, forbids self-approval (`user != proposal.created_by`), writes an `Approval` row and flips the proposal to `accepted` or `rejected`. Rejection allows a new version, which returns the proposal to `draft`.
  - Contract lifecycle: create only from a proposal with an accepted version and no existing contract; status starts `draft`; allowed transitions are `draft -> active`, `active -> signed` (sets `signed_at` if empty), `signed -> closed`, and `draft|active|signed -> cancelled`; other transitions are rejected with 400. Packages and sites are editable only while the contract is `draft` or `active`.
  - Permissions: new `Role.can_manage_commercial` flag (exposed in `UserSerializer.role_permissions` and `RoleSerializer`) granted by the role catalog to full-management roles (`ceo`, `CTO`), `sales`, and superusers (user flag); `accountant`, `design_engineer`, portal `client`, and other roles are `False`. The existing catalog has uppercase `CTO` and `sales` but no `sales_manager` or `limited-test` standard roles; `limited-test` is treated as any non-commercial internal role (both are non-writers with default `False`). `core/migrations/0011_role_can_manage_commercial.py` adds the field and re-applies `ensure_standard_roles` for existing tenants so existing standard roles receive the capability; superusers can also edit roles via the role API.
  - Commercial API permissions: authenticated internal same-tenant users; safe methods require `can_manage_commercial` OR the `accountant` role; unsafe methods require `can_manage_commercial`; portal clients, users without a tenant, and anonymous requests are denied. Cross-tenant list/detail access is filtered/404 and service guards reject cross-tenant anchors, proposals, packages and sites.
  - Endpoints: `ProposalViewSet` at `/api/commercial/proposals/` with `versions` (GET/POST), `submit-version` and `decide-version` actions; `ContractViewSet` at `/api/commercial/contracts/` with `transition`, `packages` (GET/POST plus `packages/{id}/` PATCH/PUT/DELETE) and `sites` (GET/POST plus `sites/{id}/` PATCH/PUT/DELETE); read-only `ApprovalViewSet` at `/api/commercial/approvals/` filterable by `proposal_version`, `contract` and `decision`. Lists filter proposals by status/anchor type/search title/scope and contracts by status/search contract number, with allowed ordering fields.
  - Admin registers all six models with inlines for versions/packages/sites and read-only audit/identity fields. Database migration `commercial.0001_initial` is reversible (`commercial 0001 -> zero -> 0001` verified); `core.0011` adds the role flag and re-syncs standard roles (reverse is a no-op for data and drops the field).
  - Workflow app, Lead model fields, CRM inquiry conversion, Program/Package/Site models and all pre-existing tests are untouched. No server-side PDF, e-signature, FX conversion, Celery reminders, multi-step approval/delegation engine or automatic contract activation is added; proposal print is browser print-to-PDF.
- **Consequences:** Commercial proposals and contracts are reproducible, tenant-scoped and auditable without altering CRM/project models. Currency is metadata only (no conversion); package/site snapshots remain valid if the referenced catalog rows change or are removed. `signed_at` is set on the `active -> signed` transition manually by an authorized user (no e-signature). No-self-approval is a soft SoD-lite rule (creator exclusion only, no separate tenant-level approver policy), and single-step approval/delegation are deferred post-Beta.

---

## ADR-027: DEV-08a — Lead→Project conversion per BR-08-01 (Option C)

- **Status:** Accepted (DEV-08a, 2026-01-02)
- **Context:** BR-08-01 mandates that converted Projects inherit `Lead.code` as their code, require an accepted Contract with a persisted `contract_number`, and preserve the Lead reference. `Lead.contract_number` is a free-text field (not authoritative). `Project.lead` (`OneToOneField`) already exists and is reused. `Proposal.project` FK exists but is out of scope.
- **Decision:**
  - `Project.code = Lead.code` verbatim (`max_length` 32→40 to match `Lead.code`).
  - `Project.contract = OneToOneField(commercial.Contract, null=True, blank=True, PROTECT, related_name='project')`.
  - `Project.lead` reused unchanged; `Lead.reference_code` is a Python `@property` alias to `self.code` — no DB column.
  - Valid contract statuses: `Contract.Status.ACTIVE`, `Contract.Status.SIGNED`.
  - `Lead.status` untouched by conversion (guard only: `status != 'lost'`); `Lead.contract_number` ignored and never copied to Project or Contract.
  - `Proposal.project` NOT modified (Option A).
  - Endpoint: `POST /api/crm/leads/{id}/convert/`; permission `can_create_project` or superuser.
  - Response: `201` create / `200` replay / `409` conflict / `400` validation.
  - Replay conflict (`409`) if request supplies different `contract_id` or `client_id`.
  - Model invariants enforced via explicit `Project.full_clean()` in service; no auto-`full_clean` in `save()`.
  - `IntegrityError` handling: nested atomic savepoint; distinguish same-Lead / same-Contract / same-code.
  - `AuditLog`: `object_id=None` (first use of this pattern; precedent: `import_sites.py`), `object_code=project.code`, `changes['project_id']=str(project.id)` for UUID trace.
  - Existing `/api/health/` reused unchanged — no changes to `core/health.py` or `config/urls.py`.
- **Consequences:**
  - `Lead.code` must be non-blank for conversion (`400 lead_code` otherwise).
  - Existing Projects unaffected; no backfill.
  - Project created in `Project.Status.DRAFT`; workflow submission out of scope.
  - `object_id=None` is a new audit pattern — traceability via `object_code` + `changes['project_id']`.
  - No frontend in DEV-08a (deferred to DEV-08b).

---

## ADR-028: DEV-08b — Delivery records, Installation Units & Portal Delivery API

- **Status:** Accepted (DEV-08b, 2026-01-02)
- **Context:** After Lead→Project conversion (ADR-027), the delivery phase needs per-site delivery tracking, installation units with a pending→installed→verified lifecycle, and read-only client portal visibility. Frontend is deferred to DEV-09.
- **Decision:**
  - `DeliveryRecord` has `tenant`, denormalized `project` (`PROTECT`, derived by the service from `Site.program → project` or `Site.lead → project`), `site` (`PROTECT`), status state machine (`planned`, `in_progress`, `installed`, `commissioned`, `handed_over`, `on_hold`, `cancelled`), milestone timestamps, `progress_pct` (0–100), notes and audit user FKs (`SET_NULL`). No `code` field — id only.
  - Partial unique constraint allows one active delivery per site (`planned/in_progress/on_hold/installed/commissioned`); handed-over/cancelled sites may receive a new delivery.
  - `InstallationUnit` belongs to a delivery (CASCADE) with tenant guard, unit types (panel/inverter/battery/mounting/cabling/meter/other), quantity > 0 check, optional serial number only when quantity ≤ 1, and `installed_by`/`verified_by` `SET_NULL` to preserve unit history if users are deleted.
  - Site→Project derivation conflicts (none or multiple projects) return deterministic `400 site`.
  - Services (`apps/projects/services/delivery.py`) are atomic, lock the main record with `select_for_update`, write `AuditLog` only after a successful state change, and roll back the whole transaction if audit fails. Tenant guards enforce delivery/site/project/unit tenant consistency at service level.
  - `verify_unit` requires both unit status `installed` and `installed_at` recorded.
  - Internal API: `/api/deliveries/` (list/retrieve/create/transition/units) and `/api/installation-units/` (list/retrieve/create/install/verify/destroy), guarded by `DeliveryAccessPermission(SiteAccessPermission)` with `READ_ACTIONS = {"list", "retrieve", "units"}`.
  - Portal API: read-only `@action`s on `PortalProjectViewSet` nested under project code: `deliveries`, `deliveries/{id}`, `deliveries/{id}/units`. Draft projects and foreign clients remain excluded through existing `get_queryset`; portal serializers omit `serial_number`.
  - No `core` migration / no `can_view_own_projects` permission (dropped; portal auth stays Client JWT `request._client`).
- **Consequences:**
  - `projects` migration `0010_delivery_and_installation_unit` reversible `0009 → 0010 → 0009 → 0010`.
  - Portal delivery endpoints are GET-only; POST/PUT/PATCH/DELETE return 405.
  - Frontend for delivery/portal delivery remains deferred to DEV-09.
