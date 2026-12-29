import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api/client'
import AuditLogList from '../components/AuditLogList'

export default function AuditLogs() {
  const [logs, setLogs] = useState([])
  const [count, setCount] = useState(0)
  const [page, setPage] = useState(1)
  const [hasNext, setHasNext] = useState(false)
  const [hasPrev, setHasPrev] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  async function loadLogs(pageNum) {
    setLoading(true)
    setError('')
    try {
      const res = await api.get(`/audit-logs/?page=${pageNum}`)
      if (Array.isArray(res.data)) {
        setLogs(res.data)
        setCount(res.data.length)
        setHasNext(false)
        setHasPrev(false)
      } else {
        setLogs(res.data.results || [])
        setCount(res.data.count || 0)
        setHasNext(!!res.data.next)
        setHasPrev(!!res.data.previous)
      }
      setPage(pageNum)
    } catch {
      setError('خطا در دریافت گزارش فعالیت')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadLogs(1)
  }, [])

  return (
    <div
      dir="rtl"
    >

      <main className="max-w-5xl mx-auto space-y-4">
        {error && (
          <div className="bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-400 rounded-lg p-4 text-sm">
            {error}
          </div>
        )}

        <div className="flex justify-between items-center text-sm text-slate-600 dark:text-slate-400">
          <span>تعداد کل: {count}</span>
          <Link
            to="/tasks"
            className="text-blue-600 dark:text-blue-400 hover:underline"
          >
            پیگیری‌های من →
          </Link>
        </div>

        {loading ? (
          <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-12 text-center text-slate-500 dark:text-slate-400">
            در حال بارگذاری...
          </div>
        ) : (
          <AuditLogList logs={logs} />
        )}

        {(hasPrev || hasNext) && (
          <div className="flex justify-center items-center gap-2">
            <button
              disabled={!hasPrev}
              onClick={() => loadLogs(page - 1)}
              className="px-3 py-1.5 text-sm bg-white dark:bg-slate-800 border border-slate-300 dark:border-slate-600 rounded-lg disabled:opacity-40"
            >
              → قبلی
            </button>
            <span className="px-3 py-1.5 text-sm text-slate-600 dark:text-slate-400">
              صفحه {page}
            </span>
            <button
              disabled={!hasNext}
              onClick={() => loadLogs(page + 1)}
              className="px-3 py-1.5 text-sm bg-white dark:bg-slate-800 border border-slate-300 dark:border-slate-600 rounded-lg disabled:opacity-40"
            >
              بعدی ←
            </button>
          </div>
        )}
      </main>
    </div>
  )
}