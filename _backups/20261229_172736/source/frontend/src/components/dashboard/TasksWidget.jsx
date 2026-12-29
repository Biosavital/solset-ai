import { useMemo } from 'react'
import { Link } from 'react-router-dom'

export default function TasksWidget({
  overdueTasks,
  todayTasks,
  thisWeekTasks,
  sortedTasks,
  taskTab,
  setTaskTab,
  onComplete,
}) {
  const visibleTasks = useMemo(() => {
    if (taskTab === 'overdue') return overdueTasks
    if (taskTab === 'today') return todayTasks
    if (taskTab === 'week') return thisWeekTasks
    return sortedTasks
  }, [taskTab, sortedTasks, overdueTasks, todayTasks, thisWeekTasks])

  if (sortedTasks.length === 0) return null

  return (
    <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 mb-4">
        <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100 flex items-center gap-2 flex-wrap">
          🔔 پیگیری‌های باز ({sortedTasks.length})
          {overdueTasks.length > 0 && (
            <span className="text-xs bg-red-100 dark:bg-red-900/40 text-red-700 dark:text-red-300 px-2 py-0.5 rounded-full">
              {overdueTasks.length} عقب‌افتاده
            </span>
          )}
        </h2>

        <div className="flex flex-wrap gap-1 text-xs">
          <button
            onClick={() => setTaskTab('all')}
            className={`px-3 py-1.5 rounded-lg ${
              taskTab === 'all'
                ? 'bg-blue-600 text-white'
                : 'bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-600'
            }`}
          >
            همه ({sortedTasks.length})
          </button>
          <button
            onClick={() => setTaskTab('overdue')}
            className={`px-3 py-1.5 rounded-lg ${
              taskTab === 'overdue'
                ? 'bg-red-600 text-white'
                : 'bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-600'
            }`}
          >
            عقب‌افتاده ({overdueTasks.length})
          </button>
          <button
            onClick={() => setTaskTab('today')}
            className={`px-3 py-1.5 rounded-lg ${
              taskTab === 'today'
                ? 'bg-orange-600 text-white'
                : 'bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-600'
            }`}
          >
            امروز ({todayTasks.length})
          </button>
          <button
            onClick={() => setTaskTab('week')}
            className={`px-3 py-1.5 rounded-lg ${
              taskTab === 'week'
                ? 'bg-yellow-600 text-white'
                : 'bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-600'
            }`}
          >
            این هفته ({thisWeekTasks.length})
          </button>
        </div>
      </div>

      {visibleTasks.length === 0 ? (
        <p className="text-slate-500 dark:text-slate-400 text-center py-6 text-sm">
          {taskTab === 'overdue'
            ? 'هیچ پیگیری عقب‌افتاده‌ای نداری ✅'
            : taskTab === 'today'
            ? 'پیگیری برای امروز نداری'
            : taskTab === 'week'
            ? 'پیگیری برای این هفته نداری'
            : 'پیگیری بازی نداری'}
        </p>
      ) : (
        <div className="space-y-2">
          {visibleTasks.slice(0, 10).map((task) => {
            const isOverdue =
              task.due_date && new Date(task.due_date) < new Date()
            return (
              <div
                key={task.id}
                className={`flex items-center justify-between gap-3 p-3 border rounded-lg ${
                  isOverdue
                    ? 'border-red-300 dark:border-red-700 bg-red-50/50 dark:bg-red-900/20'
                    : 'border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700/50'
                }`}
              >
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <Link
                      to={`/leads/${task.lead}`}
                      className="font-medium text-blue-600 dark:text-blue-400 hover:underline text-sm"
                    >
                      {task.lead_title}
                    </Link>
                    {isOverdue && (
                      <span className="text-xs bg-red-100 dark:bg-red-900/40 text-red-700 dark:text-red-300 px-2 py-0.5 rounded-full">
                        عقب‌افتاده
                      </span>
                    )}
                  </div>
                  <div className="text-xs text-slate-600 dark:text-slate-400 mt-1 truncate">
                    {task.description}
                  </div>
                  {task.due_date && (
                    <div
                      className={`text-xs mt-1 ${
                        isOverdue
                          ? 'text-red-600 dark:text-red-400 font-medium'
                          : 'text-slate-500 dark:text-slate-400'
                      }`}
                    >
                      سررسید: {new Date(task.due_date).toLocaleString('fa-IR')}
                    </div>
                  )}
                </div>
                <button
                  onClick={() => onComplete(task.id)}
                  className="text-xs bg-green-600 hover:bg-green-700 text-white px-3 py-1.5 rounded-lg shrink-0"
                >
                  انجام شد
                </button>
              </div>
            )
          })}
          {visibleTasks.length > 10 && (
            <div className="text-xs text-slate-500 dark:text-slate-400 text-center pt-2">
              و {visibleTasks.length - 10} پیگیری دیگر...
            </div>
          )}
        </div>
      )}
    </div>
  )
}