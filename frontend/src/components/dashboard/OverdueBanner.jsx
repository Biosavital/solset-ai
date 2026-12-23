export default function OverdueBanner({ overdueCount, onViewOverdue }) {
  if (!overdueCount) return null

  return (
    <div className="bg-red-50 dark:bg-red-900/30 border-2 border-red-300 dark:border-red-700 rounded-xl p-4 flex items-center justify-between">
      <div className="flex items-center gap-3">
        <span className="text-2xl">⚠️</span>
        <div>
          <div className="font-semibold text-red-700 dark:text-red-300">
            {overdueCount} پیگیری عقب‌افتاده داری!
          </div>
          <div className="text-xs text-red-600 dark:text-red-400">
            سررسید این پیگیری‌ها گذشته است.
          </div>
        </div>
      </div>
      <button
        onClick={onViewOverdue}
        className="bg-red-600 hover:bg-red-700 text-white text-sm font-medium px-3 py-1.5 rounded-lg shrink-0"
      >
        مشاهده
      </button>
    </div>
  )
}