export default function LeadsToolbar({
  search,
  onSearchChange,
  statusFilter,
  onStatusChange,
  onExport,
  onCreate,
}) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <input
        type="text"
        value={search}
        onChange={(e) => onSearchChange(e.target.value)}
        placeholder="جستجو در عنوان، نام، موبایل..."
        className="px-3 py-2 border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-slate-100 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-[var(--brand)] w-56"
      />
      <select
        value={statusFilter}
        onChange={(e) => onStatusChange(e.target.value)}
        className="px-3 py-2 border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-slate-100 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-[var(--brand)]"
      >
        <option value="all">همه وضعیت‌ها</option>
        <option value="new">جدید</option>
        <option value="contacted">تماس گرفته</option>
        <option value="qualified">واجد شرایط</option>
        <option value="lost">از دست رفته</option>
      </select>
      <button
        onClick={onExport}
        className="bg-green-600 hover:bg-green-700 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors"
      >
        خروجی CSV
      </button>
      <button
        onClick={onCreate}
        className="text-white text-sm font-medium px-4 py-2 rounded-lg transition-all hover:brightness-90"
        style={{ backgroundColor: 'var(--brand)' }}
      >
        + افزودن سرنخ
      </button>
    </div>
  )
}