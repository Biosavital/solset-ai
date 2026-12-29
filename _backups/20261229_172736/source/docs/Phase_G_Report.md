# Solset-IR Phase G — گزارش کامل پیشرفت

**تاریخ:** ۱۴۰۵/۱۰/۰۵ (2026-12-25)
**پروژه موردی:** PetroTechSan — Dehaghan 10 MW Solar Power Plant (EPCC-F)
**Backend:** Django 5.0 + DRF + SQLite (dev)
**Frontend:** React 19 + Vite 8 + TailwindCSS 4 + React Router 7 + axios

---

## ۱. نمای کلی — چه ساخته شد

از شروع Phase G تا امروز، این چرخه کامل شد:


---

## ۲. تصمیمات کلیدی — چرا این‌طور شد

### معماری
| تصمیم | دلیل |
|---|---|
| **Project جدا از Lead** | Lead = فرصت فروش، Project = پروژه واقعی. OneToOne link |
| **Tenant BRD (ما) + Tenant PTS (کارفرما)** | جداسازی auth. admin در BRD، client در PTS |
| **Client model جدا از User** | کارفرما نیازی به سیستم RBAC ندارد — فقط login + portal |
| **دو سیستم Auth جدا** | `User` → `/api/token/` (internal) — `Client` → `/api/client/token/` (portal). توکن `client_access` با `actor_type: client` |
| **Workflow state machine ساده** | draft → pending_pm → pending_pmo → approved → published. ۶ action، reject با دلیل اجباری |
| **RBAC دو سطح** | نقش‌های BRD (planner, PM, PMO) + نقش‌های PTS (client). Superuser bypass برای dev |

### داده
| تصمیم | دلیل |
|---|---|
| **WBS L1 فقط** (۸ فاز `DSP-1..8`) + ۵ مایلستون قراردادی | WBS L2/L3 (۵۰+ ردیف) برای پورتال کارفرما زیادی ریز است |
| **Document visibility هوشمند** | PM/OM → client. Types (sld/lay/spc/dat/dos/tst/arc) → client. بقیه internal |
| **`doc_number` جدا از `name`** | برای فیلتر/گروه‌بندی. pattern `DSP-{DISC}-{TYPE}-{num}` |
| **Milestone `due_date` nullable** | بعضی milestone‌ها نسبی هستند (مثلاً "6 ماه بعد از تنفیذ") |
| **Payment empty** | EPC-F ⇒ ساختار پرداخت قراردادی نیست. پرداخت‌ها اختیاری |
| **`Project.lead` OneToOne nullable** | برای legacy یا import مستقیم |

### Frontend
| تصمیم | دلیل |
|---|---|
| **CSS variables** (`--brand`, `--surface`, ...) | dark mode خودکار، per-tenant branding |
| **Flat header در internal، banner در portal** | internal = dashboard style. portal = standalone brand banner |
| **KPI linking** | هر کارت → صفحه مربوطه |
| **Table-based به‌جای component library** | light وزن، کنترل کامل |

---

## ۳. شماره‌ها — وضعیت نهایی

### Backend — مدل‌ها

| مدل | تعداد در DB | فیلدهای کلیدی |
|---|---|---|
| **Project** | ۱ (DSP) | code, name, status, e/p/c/f_progress, budget, currency, section, lead |
| **Milestone** | ۱۳ | ۵ قراردادی (DSP-0-1..0-5) + ۸ WBS L1 (DSP-1..8) |
| **Document** | ۸۴ | ۴۰ client + ۴۴ internal. `doc_number`, `discipline`, `submit_class`, `revision`, `status` |
| **Payment** | ۰ | — |
| **Ticket** | ۲ | ۱ client + ۱ internal. `source`, `status`, `created_by` OR `created_by_client` |
| **TicketMessage** | ۰ | author_type: user OR client |
| **MeetingRequest** | ۰ | `requested_by` OR `requested_by_client` |
| **ProjectWorkflowLog** | ۴ | submit, approve_pm, approve_pmo, publish |

### Backend — Endpoints

**Internal** (`/api/`):
- `GET/POST /projects/` (list)
- `GET /projects/:code/` (detail + counts)
- `POST /projects/:code/transition/`
- `GET /projects/:code/{milestones,documents,payments,tickets,meeting-requests,workflow-logs,available-actions}/`
- `GET /tickets/` + `POST /tickets/:id/messages/` + `POST /tickets/:id/set-status/`
- `GET /meeting-requests/` + `POST /meeting-requests/:id/respond/`

**Portal** (`/api/portal/`):
- `GET /projects/` (فقط published)
- `GET /projects/:code/` (بدون budget بعد از Phase 3-G)
- `GET /projects/:code/{milestones,documents (client only),tickets}/`
- `POST /projects/:code/tickets/` + `POST /projects/:code/tickets/:id/messages/` + `POST /projects/:code/tickets/:id/reopen/`
- `GET/POST /projects/:code/meeting-requests/`

### Frontend — صفحات

**Internal:**
- `/` — Dashboard (KPI 7 کارت، TicketsWidget، MeetingRequestsWidget)
- `/projects` — لیست پروژه‌ها
- `/projects/:code` — ۷ تب: overview / milestones / documents / payments / tickets / meetings / workflow
- `/tickets` — همه تیکت‌ها
- `/tickets/:id` — ticket detail (thread + actions)
- `/leads` + `/leads/new` + `/leads/:id` — CRM
- `/clients` — کارفرماها
- `/meetings` — همه درخواست‌های جلسه
- `/team` + `/roles` + `/profile` + `/settings` — user/role/tenant
- `/audit-logs` — لاگ‌ها

**Portal:**
- `/portal/login`
- `/portal/projects` — لیست published
- `/portal/projects/:code` — ۵ تب: overview / milestones / documents (client only) / tickets / meetings
- `/portal/projects/:code/tickets/:id` — ticket detail (client-side)

### Tests

**`apps/projects/tests/test_api.py`** — ۱۶ تست سبز:
- WorkflowTests (۶): submit، full flow، wrong role، invalid state، reject pm، reject pmo
- PermissionTests (۵): internal/portal isolation، published-only filter
- DocumentVisibilityTests (۲): internal all، portal client-only
- TicketTests (۳): internal create، client create، validation

---

## ۴. کارهای انجام‌شده — Timeline

### Phase 1 (Models + Import + Admin)
- Models: `Project`, `Milestone`, `Payment`, `Document`
- Admin با inline
- ۴ management command (`import_projects`, `import_milestones`, `import_documents`, `import_payments`)
- Tenant/Client setup: BRD/PTS + PetroTechSan
- Data import: ۱ project + ۱۳ milestone + ۸۴ document
- Migrations: 0001

### Phase 2 (Workflow + RBAC + Portal API)
- Models: `ProjectWorkflowLog`, `Ticket`, `TicketMessage`, `MeetingRequest`
- Workflow service: state machine + RBAC guards + rejection با دلیل
- Permissions: `IsClientPortal`, `IsInternalUser`, `IsPlanner`, `IsPM`, `IsPMO`
- Serializers: ۸ تا
- Views: `ProjectViewSet` (internal) + `PortalProjectViewSet` (portal)
- URLs: `/api/projects/...` + `/api/portal/...`
- Role seed: planner, pmo (BRD) + client (PTS)
- Migration: 0003

### Phase 3 (Frontend + Fixes)
- **3-A/B**: `Projects.jsx` + `ProjectDetail.jsx` (internal)
- **Theme**: CSS vars alignment با Dashboard
- **3-C**: `PortalProjects.jsx` + `PortalProjectDetail.jsx` (project-facing)
- **Portal Auth fix**: `ClientJWTAuthentication` — `request._client` نه `request.user`. `IsClient` جای `IsAuthenticated`
- **3-D**: `KpiCard` linking + `TicketsWidget` + `MeetingRequestsWidget` + `LeadsPage` + `ClientsPage` + `MeetingsPage`
- **3-E**: `TicketDetailPage` + `PortalTicketDetailPage` + ticket lifecycle (thread، status، reopen)
- **Migrations**: 0002 (Document fields), 0004 (created_by_client), 0005 (author_client)

### Phase 3-F (Ticket Lifecycle — تکمیل شده)
- `TicketMessage.author` nullable + `author_client`
- `POST /api/tickets/:id/messages/` + `POST /api/tickets/:id/set-status/`
- Portal: `GET .../tickets/:id/`, `POST .../messages/`, `POST .../reopen/`
- `TicketDetailPage` + `PortalTicketDetailPage`
- Fix links: TicketsWidget → `/tickets/:id`, TicketsPage → detail، ProjectDetail tickets tab → detail

---

## ۵. کارهای باقی‌مانده

### Phase 3-G — Portal v2 (اولویت بالا) ⭐

بعد از تحلیل `DSP-WBS-CBS-Rev00-5.xlsx`:

**یافته‌های کلیدی:**
- **Procurement = ۴۸٪ وزن پروژه!** — `PRO-010` ماژول PV تنها ۲۸٪ کل پروژه
- ۵ مایلستون قراردادی: Effective, NTP, Substantial completion, COD, Final completion
- ۸ WBS L1 با وزن: DSP-3 (تامین) = ۴۸.۳٪، DSP-5 (نصب) = ۱۴٪، DSP-4 (سیویل) = ۶٪
- **EPC-F ⇒ پرداخت از کارفرما نیست** — `budget` و `currency` باید از پورتال **hide** شود

**اقدامات:**
- مدل `ProcurementItem` (long-lead items + status: not_started → delivered)
- مدل `ProgressSnapshot` (ماهانه: E/P/C/F + narrative + file)
- فیلد `Milestone.weight` (وزن WBS L1)
- Seed از فایل: ۸ وزن + ۱۰ long-lead item
- ۳ تب جدید در پورتال:
  1. **پیشرفت (WBS)** — ۸ فاز با وزن و درصد
  2. **سفارش‌های کلیدی** ⭐ — long-lead items با PO date، expected delivery، status
  3. **گزارش‌های ماهانه** — snapshot table + progress chart
- **حذف `budget` / `currency`** از `ProjectSerializer` (portal only)
- افزودن `start_date`/`end_date` از `Schedule` sheet

### Phase 3-H — تکمیلی (اولویت متوسط)

| مورد | توضیح |
|---|---|
| **Payments UI** | admin form برای ایجاد پرداخت |
| **Document file upload** | ضمیمه PDF (الان `file` خالی) |
| **Milestone progress inline edit** | ۰٪ → قابل ویرایش |
| **Project dates** | `start_date`/`end_date` از Schedule |
| **Comments** | روی اسناد و پروژه |
| **Notifications bell** | badge جدید تیکت/جلسه |

### فازبندی کلی (از فایل `DSP-WBS-CBS` باقی)

ماژول‌های progress.js که هنوز ۰٪ هستند:
- CRM: 83% (Kanban board pending)
- Client Portal: 55% (final structure)
- Project / Inventory / Finance: 30% (Task + Kanban، Warehouse، Invoices، Net Metering)
- Site / Survey: 0%
- Design (2D): 0%
- Simulation: 0%
- BOM: 0%
- Quote + PDF: 0%

---

## ۶. نکات مهم و درس‌آموخته‌ها

### فنی
1. **Case sensitivity روی Windows** — `SERVICES` ≠ `services` در Python import. پوشه‌ها همیشه lowercase.
2. **Notepad مشکل indent** — برای Python از VS Code یا کپی مستقیم از code block استفاده کن
3. **دو Auth Model** — `User` (internal) و `Client` (portal). middleware JWT برای هر کدام جداست
4. **`request._client`** — نه `request.user`. middleware اختصاصی `ClientJWTAuthentication` این را set می‌کند
5. **Test DB** — test runner DB جدید می‌سازد. `objects.get()` fail می‌کند، `objects.create()` یا `update_or_create()` لازم است
6. **Migration را در Python `compile()` قبل از نوشتن چک کن** — از خطا جلوگیری می‌کند
7. **`findstr` case-sensitive است** — برای نام‌ها `/i` استفاده کن یا case-match دقیق

### معماری
1. **CSS variables + dark mode** — هرگز `bg-white` hard-code نکن. همیشه `style={{background: 'var(--surface)'}}`
2. **KPI linking** — UX خیلی بهتر. کاربر کلیک می‌کند → صفحه مرتبط
3. **Visibility هوشمند** — pattern-based (discipline + type) بهتر از per-document set
4. **State machine در service** — نه در view. view فقط validation + audit

### Domain
1. **EPC-F ≠ EPC** — پرداخت milestone-based نیست. `Payment` می‌تواند خالی بماند
2. **Long-lead procurement** — برای کارفرما مهم‌ترین ریسک. باید visible باشد (Phase 3-G)
3. **WBS L1 = ۸ فاز** — L2/L3 برای پورتال ریز است
4. **وزن WBS** — ۴۸٪ پروژه در تامین! این باید در UI برجسته باشد

---

## ۷. سؤالات باز — برای فردا

### فوری (Phase 3-G decisions)
1. **Chart** — SVG دستی یا `recharts`؟
2. **Report file attach** — snapshot + narrative، یا فقط narrative؟
3. **`start_date`/`end_date`** — از `Schedule` sheet استخراج شود؟
4. **`delay_cause`** — hide یا show در پورتال؟

### متوسط
5. **Document file upload** — چه زمانی؟
6. **Payments** — آیا اصلاً نیاز است (EPC-F)؟
7. **Notification bell** — اولویت دارد؟

### بزرگ (فازهای بعدی)
8. **Deployment** — دو محیط از یک کدبیس (هنوز تصمیم نگرفته)
9. **Test coverage** — تست‌های E2E؟
10. **What's next** — بعد از Phase G، کدام ماژول: CRM/Kanban؟ Design 2D؟ Site/Survey؟

---

## ۸. دستورهای مفید (bookmark)

### Backend
```cmd
cd D:\solset-ir\source\backend

:: migrations
.venv\Scripts\python.exe manage.py makemigrations projects
.venv\Scripts\python.exe manage.py migrate

:: check
.venv\Scripts\python.exe manage.py check

:: tests (16)
.venv\Scripts\python.exe manage.py test apps.projects.tests -v 1

:: runserver
.venv\Scripts\python.exe manage.py runserver

:: shell
.venv\Scripts\python.exe manage.py shell