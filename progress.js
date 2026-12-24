// =====================================================================
// PROGRESS DATA — Solset-IR
//
// برای به‌روزرسانی: مقادیر done را از false به true تغییر بده،
// ذخیره کن، سپس dashboard.html را در مرورگر Refresh کن.
// =====================================================================

window.PROGRESS = {
  project: "Solset-IR",
  updated: "2026-12-24",
phase: "روز ۳ از ۵ — API Docs + Plan admin + Git cleanup",
overallPercent: 48,
  modules: [
    {
      name: "پایه SaaS",
      percent: 100,
      status: "done",
      items: [
        { name: "Django 5 + DRF + JWT", done: true },
        { name: "مدل‌های Tenant, Role, User, Invitation", done: true },
        { name: "Client portal (Client model + auth)", done: true },
        { name: "Audit log + signals", done: true },
        { name: "CurrencyRate model", done: true },
        { name: "Frontend setup (React + Vite + RTL)", done: true },
        { name: "AuthContext + ThemeContext", done: true },
        { name: "Branding (لوگو، رنگ، تگ‌لاین)", done: true },
        { name: "Login, Register, Join, Profile, Settings", done: true },
      ],
      next: null,
    },
    {
      name: "CRM — سرنخ‌ها",
      percent: 83,
      status: "done",
      items: [
        { name: "مدل Lead + Activity + ProjectLog", done: true },
        { name: "API: list, create, update, detail", done: true },
        { name: "صفحه Leads list", done: true },
        { name: "Lead form", done: true },
        { name: "Lead detail", done: true },
        { name: "Kanban board", done: false },
      ],
      next: "Kanban اختیاری — فعلاً بگذر",
    },

    {
      name: "Plan / Subscription",
      percent: 70,
      status: "in-progress",
      items: [
        { name: "مدل Plan + FK به Tenant", done: true },
        { name: "Seed: Free / Starter / Pro / Enterprise", done: true },
        { name: "Helper: check_user_limit, check_lead_limit", done: true },
        { name: "اعمال روی LeadViewSet.create", done: true },
        { name: "تست‌های محدودیت (۴ تست)", done: true },
        { name: "اعمال روی Invitation (تیم)", done: false },
        { name: "UI مدیریت پلن (admin)", done: false },
      ],
      next: "اعمال روی Invitation (تیم) + ثبت Plan در admin",
    },

{
  name: "API Docs (Swagger)",
  percent: 100,
  status: "done",
  items: [
    { name: "drf-spectacular نصب شد", done: true },
    { name: "تنظیمات settings.py", done: true },
    { name: "URLهای /api/schema/ و /api/docs/", done: true },
    { name: "Swagger UI کار می‌کند", done: true },
  ],
  next: null,
},

    {
      name: "Site / Survey",
      percent: 0,
      status: "todo",
      items: [
        { name: "مدل Site (province, city, lat/lng, tariff)", done: false },
        { name: "مدل Roof (ابعاد، شیب، موانع)", done: false },
        { name: "مدل Survey (تاریخ، مهندس، یادداشت)", done: false },
        { name: "فرم Survey (وب + PWA موبایل)", done: false },
        { name: "آپلود عکس", done: false },
        { name: "نقشه Leaflet + OSM", done: false },
        { name: "iran-cities.json (۲۰ شهر)", done: false },
      ],
      next: "شروع هفته ۲ — مدل Site در اپ جدید sites",
    },
    {
      name: "Design (2D)",
      percent: 0,
      status: "todo",
      items: [
        { name: "مدل Design + Array + PanelPlacement", done: false },
        { name: "کاتالوگ Product (پنل، اینورتر)", done: false },
        { name: "بوم Konva.js با مقیاس", done: false },
        { name: "چیدمان خودکار (grid)", done: false },
        { name: "ویرایش دستی (drag)", done: false },
      ],
      next: "بعد از Site/Survey",
    },
    {
      name: "Simulation — تابش و بازدهی",
      percent: 0,
      status: "todo",
      items: [
        { name: "iran-irradiance.json (۲۰ شهر، mock NASA)", done: false },
        { name: "سرویس simulate (افت‌ها)", done: false },
        { name: "نمایش سالانه kWh و payback", done: false },
      ],
      next: "قبل از BOM — لازم برای Quote",
    },
    {
      name: "BOM",
      percent: 0,
      status: "todo",
      items: [
        { name: "مدل BOMItem", done: false },
        { name: "سرویس generate_bom (پنل، اینورتر، سازه، کابل)", done: false },
        { name: "صفحه BOM", done: false },
      ],
      next: "بعد از Design",
    },
    {
      name: "Quote + PDF فارسی",
      percent: 0,
      status: "todo",
      items: [
        { name: "مدل Quote + QuoteItem", done: false },
        { name: "Quote builder UI", done: false },
        { name: "PDF فارسی RTL (Puppeteer)", done: false },
        { name: "شماره خودکار + تاریخ شمسی", done: false },
        { name: "ارسال / تأیید", done: false },
      ],
      next: "بعد از BOM",
    },
    {
      name: "Project / Inventory / Finance",
      percent: 0,
      status: "todo",
      items: [
        { name: "مدل Project + Task + Kanban", done: false },
        { name: "انبار + موجودی", done: false },
        { name: "فاکتور رسمی فارسی", done: false },
        { name: "Net Metering + تعرفه SATBA", done: false },
      ],
      next: "بعد از Quote",
    },
  ],

  sessions: [
    { date: "2026-12-22", summary: "Backend setup + Auth + Frontend + CRM اسکلت" },
    { date: "2026-12-24", summary: "Git init + .gitignore + Dashboard" },
    { date: "2026-12-24", summary: "روز ۱+۲: Health + ۱۸ تست جداسازی + Plan model + ۴ تست محدودیت" },
    { date: "2026-12-24", summary: "روز ۳: Swagger UI + Plan admin + Git cleanup" },
  ],
};