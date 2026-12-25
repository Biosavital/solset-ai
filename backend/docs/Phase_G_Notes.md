# Phase G — Project Management & Client Portal

## Status

- **Phase 1 (DONE)**: Models, Import, Admin
- **Phase 2 (planned)**: Workflow, RBAC, Portal endpoints
- **Phase 3 (planned)**: Dashboard, UI

---

## Codes / Identifiers

| Entity | Value |
|---|---|
| Tenant (our company) | `BRD` = فن‌آوران بوردو (id=1) |
| Tenant (client portal) | `PTS` = PetroTechSan (id=2) |
| Client (`core.Client`) | PetroTechSan (id=2, tenant=BRD) |
| Project | `DSP` = Dehaghan 10 MW Solar Power Plant (EPCC-F) |
| Budget | 4,200,000 USD |

---

## Phase 1 — Decisions log

### Models
- `Project`: `code` unique per tenant; `status` draft→published; EPC-F progress; FK to `core.Client`; OneToOne to `crm.Lead` (currently null)
- `Milestone`: `due_date`, `progress` (0-100)
- `Payment`: `milestone` FK (nullable); `status` pending/paid/overdue
- `Document`: **structured metadata** (`doc_number`, `discipline`, `submit_class`, `revision`, `status`, `planned_date`, `actual_date`) + `visibility` (internal / client)

### Import commands (`apps/projects/management/commands/`)
- `import_projects` — xlsx: `code,name,client_name,section,start_date,end_date,budget,currency,description`
- `import_milestones` — xlsx: `project_code,name,description,due_date,completed_at,progress`
- `import_documents` — xlsx: full structured fields
- `import_payments` — xlsx: `project_code,amount,milestone_name,currency,due_date,paid_at,invoice_no,status`

All take `--tenant=<code>` and `--dry-run`.

### Data imported (after Phase 1)
- **Project**: 1 (`DSP`)
- **Milestones**: 10 (WBS L1: `DSP-1..DSP-8` + `DSP-0-1` Start + `DSP-0-2` Finish)
- **Documents**: ~87 (from MDL — structured metadata)
- **Payments**: 0 (empty — to be filled via template)

### Documents visibility (smart rule)
- `discipline == PM` or `OM` → **client**
- `type ∈ {sld, lay, spc, dat, dos, tst, arc}` → **client**
- Everything else → **internal**
- Rationale: PM/O&M are contractual deliverables; SLD/LAY/SPC/DAT are equipment specs & layouts (IFA); TST/DOS are handover docs. CAL/MTO/ITP/MET are internal.

### WBS structure
- `DSP` = project root (not a milestone)
- `DSP-0-1` = Start Milestones, `DSP-0-2` = Finish Milestones (kept)
- `DSP-1..DSP-8` = WBS L1 phases (kept)
- `DSP-N-M` = WBS L2/L3 (dropped from DB — too granular for portal)
- `DSP-0` = group header (dropped)

### Disposable tools — `_scripts/`
- `reports/`, `inspect/`, `patches/`, `build/`, `check/`, `clean/`
- Delete everything with `_scripts/cleanup.py` once Phase 1 fully verified
- `data/` — generated xlsx files — delete separately when no longer needed

---

## Phase 1 — Known gaps

- `Project.start_date` / `end_date`: **empty** → source: `DSP-PRO-M01-REV001.xlsx` `Schedule` sheet
- `Project.lead`: null (CRM Lead → Project conversion not implemented yet)
- `Project.delay_cause`: empty
- `Milestone.due_date` / `completed_at`: **empty** → same Schedule sheet
- `Payment`: 0 → to be filled via template
- `Document.file_path`: empty → PDFs live at `E:\Project's\...\PetroTechSan\` (189 PDFs, ~139 MB)
- `Document.submit_class` / `revision` / `status` / `planned_date` / `actual_date`: empty in v2 template → user to fill

---

## Phase 2 — Plan

### Workflow state machine