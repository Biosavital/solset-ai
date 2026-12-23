import { useMemo } from 'react'

const STATUS_LABELS = {
  new: 'جدید',
  contacted: 'تماس گرفته',
  qualified: 'واجد شرایط',
  lost: 'از دست رفته',
}

const STATUS_BAR_COLORS = {
  new: 'bg-blue-500',
  contacted: 'bg-yellow-500',
  qualified: 'bg-green-500',
  lost: 'bg-red-500',
}

export function StatusBarChart({ leads }) {
  const data = useMemo(() => {
    const counts = { new: 0, contacted: 0, qualified: 0, lost: 0 }
    for (const l of leads) {
      if (counts[l.status] !== undefined) counts[l.status] += 1
    }
    const total = leads.length || 1
    return Object.entries(counts).map(([key, count]) => ({
      key,
      label: STATUS_LABELS[key],
      count,
      percent: Math.round((count / total) * 100),
    }))
  }, [leads])

  return (
    <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-6">
      <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100 mb-4">
        توزیع وضعیت سرنخ‌ها
      </h3>
      <div className="space-y-3">
        {data.map((item) => (
          <div key={item.key}>
            <div className="flex items-center justify-between text-sm mb-1">
              <span className="text-slate-700 dark:text-slate-300">
                {item.label}
              </span>
              <span className="text-slate-500 dark:text-slate-400">
                {item.count} ({item.percent}%)
              </span>
            </div>
            <div className="w-full bg-slate-100 dark:bg-slate-700 rounded-full h-2.5 overflow-hidden">
              <div
                className={`h-full ${STATUS_BAR_COLORS[item.key]} transition-all duration-500`}
                style={{ width: `${item.percent}%` }}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export function Last7DaysChart({ leads }) {
  const days = useMemo(() => {
    const result = []
    const today = new Date()
    for (let i = 6; i >= 0; i--) {
      const d = new Date(today)
      d.setDate(today.getDate() - i)
      d.setHours(0, 0, 0, 0)
      const next = new Date(d)
      next.setDate(d.getDate() + 1)

      const count = leads.filter((l) => {
        const created = new Date(l.created_at)
        return created >= d && created < next
      }).length

      const label = d.toLocaleDateString('fa-IR', {
        weekday: 'short',
      })

      result.push({ label, count })
    }
    return result
  }, [leads])

  const max = Math.max(...days.map((d) => d.count), 1)

  return (
    <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-6">
      <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100 mb-4">
        سرنخ‌های ۷ روز اخیر
      </h3>
      <div className="flex items-end justify-between gap-2 h-32">
        {days.map((day, idx) => (
          <div key={idx} className="flex-1 flex flex-col items-center gap-1">
            <div className="text-xs text-slate-600 dark:text-slate-400 font-medium">
              {day.count > 0 ? day.count : ''}
            </div>
            <div className="w-full bg-slate-100 dark:bg-slate-700 rounded-t-md h-full flex items-end overflow-hidden">
              <div
                className="w-full bg-indigo-500 dark:bg-indigo-400 rounded-t-md transition-all duration-500"
                style={{
                  height: `${(day.count / max) * 100}%`,
                  minHeight: day.count > 0 ? '8px' : '0',
                }}
              />
            </div>
            <div className="text-xs text-slate-500 dark:text-slate-400">
              {day.label}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export function ConversionRate({ leads }) {
  const stats = useMemo(() => {
    const total = leads.length
    const qualified = leads.filter((l) => l.status === 'qualified').length
    const contactedOrMore = leads.filter(
      (l) => l.status === 'contacted' || l.status === 'qualified'
    ).length

    return {
      total,
      qualified,
      conversion: total ? Math.round((qualified / total) * 100) : 0,
      progress: total ? Math.round((contactedOrMore / total) * 100) : 0,
    }
  }, [leads])

  return (
    <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-6">
      <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100 mb-4">
        نرخ تبدیل
      </h3>
      <div className="flex items-center gap-6">
        <div className="relative w-28 h-28">
          <svg className="w-full h-full transform -rotate-90" viewBox="0 0 36 36">
            <circle
              cx="18"
              cy="18"
              r="15.915"
              fill="none"
              className="stroke-slate-200 dark:stroke-slate-700"
              strokeWidth="3"
            />
            <circle
              cx="18"
              cy="18"
              r="15.915"
              fill="none"
              className="stroke-green-600 dark:stroke-green-500"
              strokeWidth="3"
              strokeDasharray={`${stats.conversion} ${100 - stats.conversion}`}
              strokeDashoffset="0"
              strokeLinecap="round"
            />
          </svg>
          <div className="absolute inset-0 flex items-center justify-center">
            <span className="text-2xl font-bold text-green-600 dark:text-green-400">
              {stats.conversion}%
            </span>
          </div>
        </div>
        <div className="flex-1 space-y-2 text-sm">
          <div className="flex justify-between">
            <span className="text-slate-600 dark:text-slate-400">
              کل سرنخ‌ها:
            </span>
            <span className="font-semibold text-slate-900 dark:text-slate-100">
              {stats.total}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-600 dark:text-slate-400">
              واجد شرایط:
            </span>
            <span className="font-semibold text-green-600 dark:text-green-400">
              {stats.qualified}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-600 dark:text-slate-400">
              تماس گرفته یا بیشتر:
            </span>
            <span className="font-semibold text-blue-600 dark:text-blue-400">
              {stats.progress}%
            </span>
          </div>
        </div>
      </div>
    </div>
  )
}