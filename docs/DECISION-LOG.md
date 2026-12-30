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
