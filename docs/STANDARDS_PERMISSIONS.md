# Permission Model — Solset-IR

> این سند **مرجع رسمی** سیستم دسترسی پروژه است.
> هر تصمیم جدید درباره permissions باید با این سند همخوان باشد.

## Two-Tier Model

سیستم دسترسی به دو لایه تقسیم می‌شود:

| Tier | استفادہ | منبع | چه چیزی |
|---|---|---|---|
| **Tier 1 — Identity** | Workflow (چه کسی تأیید کند؟) | `Role.code` | نقش سازمانی |
| **Tier 2 — Capability** | Data filtering (چه داده‌ای ببیند؟) | `Role.can_*` flags | قابلیت |

## Tier 1 — Role Codes (Identity)

**نقش‌ها بر اساس سازمان:**

| Code | نام | مسئولیت |
|---|---|---|
| `CTO` | مدیر فن آوری | Technical lead (10/10 perms) |
| `ceo` | مدیرعامل | CEO (10/10 perms) |
| `EM` | مدیر انرژی | Energy manager |
| `project_director` | مدیر طرح | Project director |
| `project_manager` | مدیر پروژه | Project manager (PM) |
| `site_supervisor` | سرپرست کارگاه | Site supervisor |
| `design_engineer` | مهندس طراح | Design engineer |
| `procurement` | کارشناس تدارکات | Procurement |
| `hse` | افسر HSE | Health/Safety |
| `qc` | کنترل کیفیت | Quality control |
| `accountant` | حسابدار | Accountant |
| `sales` | کارشناس فروش | Sales |
| `planner` | برنامه‌ریز | Planning/control |
| `pmo` | مدیر PMO | PMO manager |
| `other` | سایر | Default |
| `client` | کارفرما | Portal client |

**Where role code is used:**
- Workflow transitions (`IsPlanner`, `IsPM`, `IsPMO`)
- Client portal auth (`IsClientPortal`)
- Internal user check (`IsInternalUser` — any non-client)

**Rule:** role code is for **organizational identity**, not for data access.

## Tier 2 — Permission Flags (Capability)

**قابلیت‌های تعریف‌شده:**

| Flag | چه کاری | کجا استفاده می‌شود |
|---|---|---|
| `can_view_all_projects` | دیدن همه پروژه‌های tenant | Projects list, KPI, payment |
| `can_create_project` | ایجاد پروژه/سرنخ | LeadViewSet.create, Lead list |
| `can_edit_project` | ویرایش پروژه/سرنخ | LeadViewSet.update |
| `can_delete_project` | حذف پروژه | Project delete |
| `can_communicate_with_client` | مکاتبه با کارفرما | TicketViewSet, MeetingRequestViewSet |
| `can_invite_client` | دعوت کارفرما به پورتال | Client setup |
| `can_manage_users` | مدیریت کاربران | Invitation, Team |
| `can_manage_roles` | مدیریت نقش‌ها | RolesSettings |
| `can_view_audit_log` | دیدن لاگ فعالیت | AuditLogs |
| `can_view_all_money` | دیدن اطلاعات مالی | Payments, Quotes (future) |

**Where flags are used:**
- Data filtering in viewsets
- UI visibility (KpiCards, RoleGuard)
- Feature gating

**Rule:** capability is for **data/feature access**.

## Decision Tree — کدام سیستم؟
