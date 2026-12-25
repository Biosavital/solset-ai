import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import portalApi from '../../api/portalClient'

const STATUS_LABELS = {
  new: 'جدید',
  contacted: 'تماس گرفته',
  qualified: 'واجد شرایط',
  lost: 'از دست رفته',
}

export default function PortalDashboard() {
  const navigate = useNavigate()
  const [me, setMe] = useState(null)
  const [leads, setLeads] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    async function load() {
      try {
        const [meRes, leadsRes] = await Promise.all([
          portalApi.get('/portal/me/'),
          portalApi.get('/portal/leads/'),
        ])
        setMe(meRes.data)
        if (meRes.data.tenant_branding?.primary_color) {
          document.documentElement.style.setProperty(
            '--brand',
            meRes.data.tenant_branding.primary_color
          )
        }
        const data = Array.isArray(leadsRes.data)
          ? leadsRes.data
          : leadsRes.data.results || []
        setLeads(data)
      } catch (err) {
        setError('خطا در دریافت اطلاعات')
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  function logout() {
    localStorage.removeItem('client_access')
    localStorage.removeItem('client_refresh')
    navigate('/portal/login')
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center text-white">
        در حال بارگذاری...
      </div>
    )
  }

  const branding = me?.tenant_branding

  return (
    <div className="min-h-screen bg-slate-100" dir="rtl">
      <header
        className="shadow-sm"
        style={{ backgroundColor: branding?.primary_color || '#7F1734' }}
      >
        <div className="max-w-5xl mx-auto px-4 py-3 flex items-center justify-between">
          <div className="text-white">
            <div className="text-lg font-bold">
              {branding?.name || 'پورتال کارفرما'}
            </div>
            {branding?.tagline && (
              <div className="text-xs text-white/70">{branding.tagline}</div>
            )}
          </div>
          <div className="flex items-center gap-3">
            {me && (
              <div className="text-sm text-white text-left">
                <div>{me.full_name}</div>
                {me.company_name && (
                  <div className="text-xs text-white/70">{me.company_name}</div>
                )}
              </div>
            )}
            <button
              onClick={logout}
              className="text-sm bg-white/10 hover:bg-white/20 text-white px-3 py-1.5 rounded-lg"
            >
              خروج
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 py-6">
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg p-4 mb-4">
            {error}
          </div>
        )}

        <h1 className="text-2xl font-bold text-slate-900 mb-4">
          پروژه‌های شما ({leads.length})
        </h1>

        {leads.length === 0 ? (
          <div className="bg-white rounded-xl shadow-sm p-8 text-center">
            <p className="text-slate-500">
              هنوز پروژه‌ای به شما تخصیص نیافته است.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {leads.map((lead) => (
              <Link
                key={lead.id}
                to={`/portal/project/${lead.code}`}
                className="block bg-white rounded-xl shadow-sm p-6 hover:shadow-md transition-shadow"
              >
                <div className="flex items-start justify-between mb-3">
                  <div>
                    <h3 className="text-lg font-bold text-slate-900">
                      {lead.title}
                    </h3>
                    <div className="text-xs text-slate-500 mt-1" dir="ltr">
                      {lead.code}
                    </div>
                  </div>
                  <span className="text-xs bg-slate-100 text-slate-700 px-2 py-0.5 rounded-full">
                    {STATUS_LABELS[lead.status] || lead.status}
                  </span>
                </div>

                {lead.contract_number && (
                  <div className="text-sm text-slate-600 mb-3">
                    شماره قرارداد: {lead.contract_number}
                  </div>
                )}

                <div className="space-y-2">
                  <div className="flex items-center justify-between text-xs text-slate-500">
                    <span>پیشرفت</span>
                    <span>{lead.progress_percent}%</span>
                  </div>
                  <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
                    <div
                      className="h-full rounded-full transition-all"
                      style={{
                        width: `${lead.progress_percent}%`,
                        backgroundColor: 'var(--brand)',
                      }}
                    />
                  </div>
                </div>

                {lead.end_date && (
                  <div className="text-xs text-slate-500 mt-3">
                    پایان: {new Date(lead.end_date).toLocaleDateString('fa-IR')}
                  </div>
                )}
              </Link>
            ))}
          </div>
        )}
      </main>
    </div>
  )
}