// =====================================================================
// PROGRESS DATA — Solset-IR
// =====================================================================
// برای به‌روزرسانی: مقادیر done را از false به true تغییر بده،
// ذخیره کن، سپس dashboard.html را در مرورگر Refresh کن.
// =====================================================================

window.PROGRESS = {
  project: "Solset-IR",
  updated: "2026-12-24",
  phase: "روز ۴ تمام شد — پایه سبک تقریباً کامل، ۱ روز باقی‌مانده",
  overallPercent: 54,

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
      percent: 100,
      status: "done",
      items: [
        { name: "مدل Plan + FK به Tenant", done: true },
        { name: "Seed: Free / Starter / Pro / Enterprise", done: true },
        { name: "Helper: check_invitation_limit, check_lead_limit, check_user_limit", done: true },
        { name: "اعمال روی LeadViewSet.create", done: true },
        { name: "اعمال روی Invitation", done: true },
        { name: "Plan در admin ثبت شد", done: true },
      ],
      next: null,
    },
    {
      name: "API Docs (Swagger)",
      percent: 100,
      status: "done",
      items: [
        { name: "drf-spectacular نصب شد", done: true },
        { name: "تنظیمات settings.py (SPECTACULAR_SETTINGS)", done: true },
        { name: "URLهای /api/schema/ و /api/docs/", done: true },
        { name: "Swagger UI کار می‌کند", done: true },
      ],
      next: null,
    },
    {
      name: "Health Check + Tests",
      percent: 100,
      status: "done",
      items: [
        { name: "Health endpoint (/api/health/)", done: true },
        { name: "۱۸ تست جداسازی Tenant", done: true },
        { name: "۴ تست Plan limit (Leads)", done: true },
        { name: "۴ تست Invitation limit", done: true },
        { name: "MD5 hasher — سرعت ۷۰x", done: true },
        { name: "۲۶ تست کل پاس", done: true },
      ],
      next: null,
    },
    {
  name: "UI Pages",
  percent: 100,
  status: "done",
  items: [
    { name: "صفحه Tasks (از useTasks hook)", done: true },
    { name: "صفحه AuditLogs (از AuditLogList component)", done: true },
    { name: "مسیرها در App.jsx", done: true },
    { name: "لینک‌های بین صفحات", done: true },
  ],
  next: null,
},
    {
      name: "Client Portal (روز ۵)",
      percent: 0,
      status: "todo",
      items: [
        { name: "صفحه Portal Dashboard", done: false },
        { name: "صفحه Portal Leads", done: false },
        { name: "داده iran-tariffs.json (SATBA placeholder)", done: false },
        { name: "آماده‌سازی برای فاز خورشیدی", done: false },
      ],
      next: "روز ۵ — پورتال مشتری + داده تعرفه",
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
      next: "شروع فاز خورشیدی — مدل Site",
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
    { date: "2026-12-24", summary: "روز ۱: Health check + ۱۸ تست جداسازی Tenant" },
    { date: "2026-12-24", summary: "روز ۲: Plan model + ۴ تست محدودیت + Admin" },
    { date: "2026-12-24", summary: "روز ۳: Swagger UI + Invitation limits + ۴ تست" },
    { date: "2026-12-24", summary: "روز ۴: صفحه Tasks + صفحه AuditLogs" },
  ],
};