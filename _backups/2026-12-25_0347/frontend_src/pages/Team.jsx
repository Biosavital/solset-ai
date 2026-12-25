import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api/client'
import { useTheme } from '../hooks/useTheme'

export default function Team() {
  const [members, setMembers] = useState([])
  const [invitations, setInvitations] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [inviteEmail, setInviteEmail] = useState('')
  const [inviteError, setInviteError] = useState('')
  const [inviting, setInviting] = useState(false)
  const [lastInviteLink, setLastInviteLink] = useState('')

  const { theme, toggleTheme } = useTheme()

  async function loadAll() {
    try {
      const [mRes, iRes] = await Promise.all([
        api.get('/team/members/'),
        api.get('/invitations/'),
      ])
      setMembers(Array.isArray(mRes.data) ? mRes.data : mRes.data.results || [])
      setInvitations(Array.isArray(iRes.data) ? iRes.data : iRes.data.results || [])
    } catch (err) {
      setError('خطا در دریافت اطلاعات تیم')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadAll()
  }, [])

  async function handleInvite(e) {
    e.preventDefault()
    setInviteError('')
    setLastInviteLink('')
    if (!inviteEmail.trim()) return
    setInviting(true)
    try {
      const res = await api.post('/invitations/', { email: inviteEmail.trim() })
      const link = `${window.location.origin}/join?code=${res.data.code}`
      setLastInviteLink(link)
      setInviteEmail('')
      await loadAll()
    } catch (err) {
      const data = err.response?.data
      if (data && typeof data === 'object') {
        const firstKey = Object.keys(data)[0]
        const msg = data[firstKey]
        setInviteError(Array.isArray(msg) ? msg[0] : String(msg))
      } else {
        setInviteError('خطا در ارسال دعوت‌نامه')
      }
    } finally {
      setInviting(false)
    }
  }

  async function handleRevoke(id) {
    if (!window.confirm('این دعوت‌نامه لغو شود؟')) return
    try {
      await api.delete(`/invitations/${id}/`)
      await loadAll()
    } catch (err) {
      alert('خطا در لغو')
    }
  }

  function copyLink(link) {
    navigator.clipboard.writeText(link).then(() => alert('لینک کپی شد!'))
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center text-white">
        در حال بارگذاری...
      </div>
    )
  }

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
            مدیریت تیم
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

      <main className="max-w-5xl mx-auto px-4 py-6 space-y-6">
        {error && (
          <div className="bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-400 rounded-lg p-4">
            {error}
          </div>
        )}

        <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-6">
          <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100 mb-4">
            دعوت عضو جدید
          </h2>
          <form onSubmit={handleInvite} className="flex flex-col md:flex-row gap-3">
            <input
              type="email"
              value={inviteEmail}
              onChange={(e) => setInviteEmail(e.target.value)}
              dir="ltr"
              placeholder="email@example.com"
              className="flex-1 px-3 py-2 border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-slate-100 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 text-left"
              required
            />
            <button
              type="submit"
              disabled={inviting}
              className="bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white text-sm font-medium px-4 py-2 rounded-lg"
            >
              {inviting ? 'در حال ارسال...' : 'ساخت لینک دعوت'}
            </button>
          </form>

          {inviteError && (
            <div className="mt-3 bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-400 text-sm rounded-lg p-3">
              {inviteError}
            </div>
          )}

          {lastInviteLink && (
            <div className="mt-4 bg-green-50 dark:bg-green-900/30 border border-green-200 dark:border-green-800 rounded-lg p-3">
              <div className="text-sm text-green-800 dark:text-green-300 font-medium mb-2">
                ✅ لینک دعوت ساخته شد — این لینک را برای کاربر بفرست:
              </div>
              <div className="flex items-center gap-2">
                <code
                  className="flex-1 text-xs bg-white dark:bg-slate-700 border border-slate-200 dark:border-slate-600 rounded px-2 py-1.5 text-slate-700 dark:text-slate-300 truncate"
                  dir="ltr"
                >
                  {lastInviteLink}
                </code>
                <button
                  onClick={() => copyLink(lastInviteLink)}
                  className="text-xs bg-green-600 hover:bg-green-700 text-white px-3 py-1.5 rounded"
                >
                  کپی
                </button>
              </div>
            </div>
          )}
        </div>

        <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-6">
          <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100 mb-4">
            اعضای فعلی ({members.length})
          </h2>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-700 text-slate-500 dark:text-slate-400">
                <th className="text-right py-2 px-2">نام</th>
                <th className="text-right py-2 px-2">ایمیل</th>
                <th className="text-right py-2 px-2">نقش</th>
              </tr>
            </thead>
            <tbody>
              {members.map((m) => (
                <tr
                  key={m.id}
                  className="border-b border-slate-100 dark:border-slate-700"
                >
                  <td className="py-2 px-2 font-medium text-slate-900 dark:text-slate-100">
                    {m.full_name || '—'}
                  </td>
                  <td className="py-2 px-2 text-slate-900 dark:text-slate-100" dir="ltr">
                    {m.email}
                  </td>
                  <td className="py-2 px-2">
                    {m.is_superuser ? (
                      <span className="inline-block px-2 py-0.5 rounded-full text-xs bg-purple-100 dark:bg-purple-900/40 text-purple-700 dark:text-purple-300">
                        سوپریوزر
                      </span>
                    ) : (
                      <span className="inline-block px-2 py-0.5 rounded-full text-xs bg-slate-100 dark:bg-slate-700 text-slate-700 dark:text-slate-300">
                        عضو
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-6">
          <h2 className="text-lg font-semibold text-slate-900 dark:text-slate-100 mb-4">
            دعوت‌نامه‌ها ({invitations.length})
          </h2>
          {invitations.length === 0 ? (
            <p className="text-slate-500 dark:text-slate-400 text-center py-4">
              هنوز دعوت‌نامه‌ای ساخته نشده است.
            </p>
          ) : (
            <div className="space-y-2">
              {invitations.map((inv) => {
                const link = `${window.location.origin}/join?code=${inv.code}`
                return (
                  <div
                    key={inv.id}
                    className="flex items-center justify-between gap-3 p-3 border border-slate-200 dark:border-slate-700 rounded-lg"
                  >
                    <div className="flex-1 min-w-0">
                      <div className="font-medium text-slate-900 dark:text-slate-100" dir="ltr">
                        {inv.email}
                      </div>
                      <div className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                        {inv.status === 'accepted' && '✅ پذیرفته شده'}
                        {inv.status === 'expired' && '⌛ منقضی شده'}
                        {inv.status === 'pending' && '⏳ در انتظار'}
                        {' · '}
                        {new Date(inv.created_at).toLocaleString('fa-IR')}
                      </div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      {inv.status === 'pending' && (
                        <>
                          <button
                            onClick={() => copyLink(link)}
                            className="text-xs bg-blue-100 dark:bg-blue-900/40 hover:bg-blue-200 dark:hover:bg-blue-900/60 text-blue-700 dark:text-blue-300 px-3 py-1.5 rounded"
                          >
                            کپی لینک
                          </button>
                          <button
                            onClick={() => handleRevoke(inv.id)}
                            className="text-xs text-red-600 dark:text-red-400 hover:text-red-800 dark:hover:text-red-300"
                          >
                            لغو
                          </button>
                        </>
                      )}
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </div>
      </main>
    </div>
  )
}