import { Link } from 'react-router-dom'
import { useTasks } from '../hooks/useTasks'
import { useTheme } from '../hooks/useTheme'

function formatDate(dateStr) {
  if (!dateStr) return '—'
  try {
    return new Date(dateStr).toLocaleDateString('fa-IR', {
      year: 'numeric', month: '2-digit', day: '2-digit',
    })
  } catch {
    return dateStr
  }
}

function StatCard({ label, value, color }) {
  return (
    <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-4">
      <div className="text-xs text-slate-500 dark:text-slate-400 mb-1">{label}</div>
      <div className={`text-2xl font-bold ${color}`}>{value}</div>
    </div>
  )
}

function TaskItem({ task, onComplete }) {
  return (
    <div className="flex items-start justify-between gap-3 p-3 border border-slate-200 dark:border-slate-700 rounded-lg">
      <div className="flex-1 min-w-0">
        <div className="font-medium text-slate-900 dark:text-slate-100">
          {task.title}
        </div>
        {task.description && (
          <div className="text-sm text-slate-600 dark:text-slate-400 mt-1">
            {task.description}
          </div>
        )}
        <div className="text-xs text-slate-500 dark:text-slate-500 mt-2 flex gap-3">
          {task.due_date && <span>سررسید: {formatDate(task.due_date)}</span>}
          {task.lead_code && <span>سرنخ: {task.lead_code}</span>}
        </div>
      </div>
      <button
        onClick={() => onComplete(task.id)}
        className="shrink-0 text-xs bg-green-600 hover:bg-green-700 text-white px-3 py-1.5 rounded"
      >
        انجام شد
      </button>
    </div>
  )
}

function Section({ title, tasks, color, onComplete }) {
  if (!tasks.length) return null
  return (
    <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-6">
      <h2 className={`text-lg font-semibold mb-4 ${color}`}>
        {title} ({tasks.length})
      </h2>
      <div className="space-y-2">
        {tasks.map((t) => (
          <TaskItem key={t.id} task={t} onComplete={onComplete} />
        ))}
      </div>
    </div>
  )
}

export default function Tasks() {
  const { theme, toggleTheme } = useTheme()
  const { overdueTasks, todayTasks, thisWeekTasks, tasks, completeTask } = useTasks()

  const seen = new Set(
    [...overdueTasks, ...todayTasks, ...thisWeekTasks].map((t) => t.id)
  )
  const otherTasks = tasks.filter((t) => !seen.has(t.id))

  return (
    <div
      className="min-h-screen bg-slate-100 dark:bg-slate-900 transition-colors"
      dir="rtl"
    >
      <header className="bg-white dark:bg-slate-800 shadow-sm">
        <div className="max-w-5xl mx-auto px-4 py-3 flex items-center justify-between">
          <Link
            to="/dashboard"
            className="text-sm text-blue-600 dark:text-blue-400 hover:underline"
          >
            ← بازگشت به داشبورد
          </Link>
          <h1 className="text-lg font-bold text-slate-900 dark:text-slate-100">
            پیگیری‌های من
          </h1>
          <button
            onClick={toggleTheme}
            className="text-sm bg-slate-200 dark:bg-slate-700 hover:bg-slate-300 dark:hover:bg-slate-600 px-3 py-1.5 rounded-lg"
            title={theme === 'dark' ? 'حالت روشن' : 'حالت تیره'}
          >
            {theme === 'dark' ? '☀️' : '🌙'}
          </button>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 py-6 space-y-4">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <StatCard
            label="عقب‌افتاده"
            value={overdueTasks.length}
            color="text-red-600 dark:text-red-400"
          />
          <StatCard
            label="امروز"
            value={todayTasks.length}
            color="text-amber-600 dark:text-amber-400"
          />
          <StatCard
            label="این هفته"
            value={thisWeekTasks.length}
            color="text-blue-600 dark:text-blue-400"
          />
          <StatCard
            label="کل"
            value={tasks.length}
            color="text-slate-700 dark:text-slate-300"
          />
        </div>

        <div className="text-left">
          <Link
            to="/audit-logs"
            className="text-sm text-blue-600 dark:text-blue-400 hover:underline"
          >
            گزارش فعالیت‌ها →
          </Link>
        </div>

        {tasks.length === 0 ? (
          <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-12 text-center">
            <div className="text-4xl mb-3">✅</div>
            <div className="text-slate-600 dark:text-slate-400">
              هیچ پیگیری فعالی نداری. آفرین!
            </div>
          </div>
        ) : (
          <>
            <Section
              title="🚨 عقب‌افتاده"
              tasks={overdueTasks}
              color="text-red-600 dark:text-red-400"
              onComplete={completeTask}
            />
            <Section
              title="📌 امروز"
              tasks={todayTasks}
              color="text-amber-600 dark:text-amber-400"
              onComplete={completeTask}
            />
            <Section
              title="📅 این هفته"
              tasks={thisWeekTasks}
              color="text-blue-600 dark:text-blue-400"
              onComplete={completeTask}
            />
            {otherTasks.length > 0 && (
              <Section
                title="📋 سایر"
                tasks={otherTasks}
                color="text-slate-700 dark:text-slate-300"
                onComplete={completeTask}
              />
            )}
          </>
        )}
      </main>
    </div>
  )
}