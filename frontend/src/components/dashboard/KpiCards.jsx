export default function KpiCards({ stats }) {
  return (
    <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
      <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-4">
        <div className="text-xs text-slate-500 dark:text-slate-400 mb-1">
          کل سرنخ‌ها
        </div>
        <div className="text-2xl font-bold text-slate-900 dark:text-slate-100">
          {stats.all}
        </div>
      </div>
      <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-4">
        <div className="text-xs text-slate-500 dark:text-slate-400 mb-1">
          جدید
        </div>
        <div className="text-2xl font-bold text-blue-600 dark:text-blue-400">
          {stats.new}
        </div>
      </div>
      <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-4">
        <div className="text-xs text-slate-500 dark:text-slate-400 mb-1">
          تماس گرفته
        </div>
        <div className="text-2xl font-bold text-yellow-600 dark:text-yellow-400">
          {stats.contacted}
        </div>
      </div>
      <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-4">
        <div className="text-xs text-slate-500 dark:text-slate-400 mb-1">
          واجد شرایط
        </div>
        <div className="text-2xl font-bold text-green-600 dark:text-green-400">
          {stats.qualified}
        </div>
      </div>
      <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-4">
        <div className="text-xs text-slate-500 dark:text-slate-400 mb-1">
          از دست رفته
        </div>
        <div className="text-2xl font-bold text-red-600 dark:text-red-400">
          {stats.lost}
        </div>
      </div>
    </div>
  )
}