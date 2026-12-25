import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import portalApi from '../../api/portalClient'

const CARD_STYLE = {
  background: 'var(--surface)',
  border: '1px solid var(--border)',
}

export default function PortalProjects() {
  const navigate = useNavigate()
  const [projects, setProjects] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    portalApi.get('/portal/projects/')
      .then(({ data }) => setProjects(Array.isArray(data) ? data : (data.results || [])))
      .catch((err) => {
        if (err.response?.status === 401) {
          navigate('/portal/login')
        } else {
          setError('خطا در بارگذاری پروژه‌ها')
        }
      })
      .finally(() => setLoading(false))
  }, [navigate])

  function logout() {
    localStorage.removeItem('client_access')
    localStorage.removeItem('client_refresh')
    navigate('/portal/login')
  }

  const avg = (p) => Math.round((p.e_progress + p.p_progress + p.c_progress + p.f_progress) / 4)

  return (
    <div dir="rtl" className="min-h-screen">
      <header style={{ background: 'var(--brand)' }} className="shadow-sm">
        <div className="max-w-5xl mx-auto px-4 py-3 flex items-center justify-between">
          <h1 className="text-lg font-bold" style={{ color: 'var(--brand-contrast)' }}>
            پروژه‌های من
          </h1>
          <button
            onClick={logout}
            className="text-sm px-3 py-1.5 rounded-lg hover:opacity-80"
            style={{ background: 'rgba(255,255,255,0.15)', color: 'var(--brand-contrast)' }}
          >
            خروج
          </button>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 py-6 space-y-4">
        {loading && (
          <div className="text-center py-8" style={{ color: 'var(--text-muted)' }}>
            در حال بارگذاری...
          </div>
        )}

        {error && (
          <div className="rounded-xl p-4 text-sm bg-red-50 text-red-700 dark:bg-red-900/20 dark:text-red-300">
            {error}
          </div>
        )}

        {!loading && !error && projects.length === 0 && (
          <div
            className="rounded-xl shadow-sm p-8 text-center"
            style={{ ...CARD_STYLE, color: 'var(--text-muted)' }}
          >
            هنوز پروژه‌ای برای نمایش وجود ندارد
          </div>
        )}

        {projects.map(p => (
          <Link
            key={p.id}
            to={`/portal/projects/${p.code}`}
            className="block rounded-xl shadow-sm p-5 hover:opacity-90 transition-opacity"
            style={CARD_STYLE}
          >
            <div className="flex justify-between items-start mb-3">
              <div>
                <h2 className="font-bold text-lg">{p.name}</h2>
                <div className="text-xs font-mono mt-1" dir="ltr" style={{ color: 'var(--text-muted)' }}>
                  {p.code}
                </div>
              </div>
              <span className="text-xs px-2 py-1 rounded-full bg-green-100 text-green-800 dark:bg-green-900/40 dark:text-green-200">
                منتشر شده
              </span>
            </div>
            <div className="space-y-2">
              <div className="flex items-center justify-between text-sm">
                <span style={{ color: 'var(--text-muted)' }}>پیشرفت کلی</span>
                <span className="font-bold">{avg(p)}%</span>
              </div>
              <div
                className="w-full rounded-full h-2 overflow-hidden"
                style={{ background: 'var(--surface-alt)' }}
              >
                <div
                  className="h-full"
                  style={{ width: `${avg(p)}%`, background: 'var(--brand)' }}
                />
              </div>
            </div>
          </Link>
        ))}
      </main>
    </div>
  )
}
