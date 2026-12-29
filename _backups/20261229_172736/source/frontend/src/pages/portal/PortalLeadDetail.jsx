import { useEffect, useState } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import portalApi from '../../api/portalClient'

const STATUS_LABELS = {
  new: 'جدید',
  contacted: 'تماس گرفته',
  qualified: 'واجد شرایط',
  lost: 'از دست رفته',
}

const ACTIVITY_ICONS = {
  call: '📞',
  note: '📝',
  meeting: '🤝',
  email: '✉️',
  followup: '🔔',
}

export default function PortalProjectDetail() {
  const { code } = useParams()
  const navigate = useNavigate()
  const [lead, setLead] = useState(null)
  const [activities, setActivities] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    async function load() {
      try {
        const [leadRes, actRes] = await Promise.all([
          portalApi.get(`/portal/leads/${code}/`),
          portalApi.get(`/portal/leads/${code}/activities/`),
        ])
        setLead(leadRes.data)
        const data = Array.isArray(actRes.data)
          ? actRes.data
          : actRes.data.results || []
        setActivities(data)
      } catch (err) {
        if (err.response?.status === 404) {
          setError('پروژه یافت نشد یا به شما تخصیص نیافته است')
        } else {
          setError('خطا در دریافت اطلاعات')
        }
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [code])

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

  if (error || !lead) {
    return (
      <div className="min-h-screen bg-slate-100 p-6" dir="rtl">
        <div className="max-w-3xl mx-auto bg-red-50 border border-red-200 text-red-700 rounded-lg p-4">
          {error || 'پروژه یافت نشد'}
        </div>
        <div className="max-w-3xl mx-auto mt-4">
          <Link to="/portal" className="text-blue-600 hover:underline">
            ← بازگشت به پروژه‌ها
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-slate-100" dir="rtl">
      <header
        className="shadow-sm"
        style={{ backgroundColor: 'var(--brand)' }}
      >
        <div className="max-w-3xl mx-auto px-4 py-3 flex items-center justify-between">
          <Link to="/portal" className="text-sm text-white hover:text-white/80">
            ← بازگشت به پروژه‌ها
          </Link>
          <h1 className="text-lg font-bold text-white">جزئیات پروژه</h1>
          <button
            onClick={logout}
            className="text-sm bg-white/10 hover:bg-white/20 text-white px-3 py-1.5 rounded-lg"
          >
            خروج
          </button>
        </div>
      </header>

      <main className="max-w-3xl mx-auto px-4 py-6 space-y-6">
        <div className="bg-white rounded-xl shadow-sm p-6">
          <div className="flex items-start justify-between mb-4">
            <div>
              <h2 className="text-xl font-bold text-slate-900">{lead.title}</h2>
              <div className="text-xs text-slate-500 mt-1" dir="ltr">
                {lead.code}
              </div>
            </div>
            <span className="text-xs bg-slate-100 text-slate-700 px-3 py-1 rounded-full">
              {STATUS_LABELS[lead.status] || lead.status}
            </span>
          </div>

          <div className="grid grid-cols-2 gap-4 text-sm mb-4">
            {lead.contract_number && (
              <div>
                <div className="text-slate-500">شماره قرارداد</div>
                <div className="font-medium text-slate-900">
                  {lead.contract_number}
                </div>
              </div>
            )}
            {lead.start_date && (
              <div>
                <div className="text-slate-500">تاریخ شروع</div>
                <div className="font-medium text-slate-900">
                  {new Date(lead.start_date).toLocaleDateString('fa-IR')}
                </div>
              </div>
            )}
            {lead.end_date && (
              <div>
                <div className="text-slate-500">تاریخ پایان</div>
                <div className="font-medium text-slate-900">
                  {new Date(lead.end_date).toLocaleDateString('fa-IR')}
                </div>
              </div>
            )}
          </div>

          <div className="space-y-2">
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-700 font-medium">پیشرفت پروژه</span>
              <span className="text-slate-900 font-bold">
                {lead.progress_percent}%
              </span>
            </div>
            <div className="w-full bg-slate-100 rounded-full h-3 overflow-hidden">
              <div
                className="h-full rounded-full transition-all"
                style={{
                  width: `${lead.progress_percent}%`,
                  backgroundColor: 'var(--brand)',
                }}
              />
            </div>
          </div>
        </div>

        <div className="bg-white rounded-xl shadow-sm p-6">
          <h3 className="text-lg font-semibold text-slate-900 mb-4">
            فعالیت‌ها ({activities.length})
          </h3>

          {activities.length === 0 ? (
            <p className="text-slate-500 text-center py-8">
              هنوز فعالیتی برای نمایش وجود ندارد.
            </p>
          ) : (
            <div className="space-y-3">
              {activities.map((act) => (
                <div
                  key={act.id}
                  className="flex gap-3 p-3 border border-slate-200 rounded-lg"
                >
                  <div className="text-2xl">
                    {ACTIVITY_ICONS[act.activity_type] || '📝'}
                  </div>
                  <div className="flex-1">
                    <div className="flex items-center justify-between mb-1">
                      <span className="font-medium text-slate-900">
                        {act.activity_type_display}
                      </span>
                      <span className="text-xs text-slate-500">
                        {new Date(act.created_at).toLocaleString('fa-IR')}
                      </span>
                    </div>
                    <p className="text-sm text-slate-700 whitespace-pre-wrap">
                      {act.description}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  )
}