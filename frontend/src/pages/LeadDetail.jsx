import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import api from '../api/client'

const STATUS_LABELS = {
  new: 'جدید',
  contacted: 'تماس گرفته',
  qualified: 'واجد شرایط',
  lost: 'از دست رفته',
}

const STATUS_COLORS = {
  new: 'bg-blue-100 text-blue-700',
  contacted: 'bg-yellow-100 text-yellow-700',
  qualified: 'bg-green-100 text-green-700',
  lost: 'bg-red-100 text-red-700',
}

const ACTIVITY_TYPES = [
  { value: 'call', label: 'تماس تلفنی', icon: '📞' },
  { value: 'note', label: 'یادداشت', icon: '📝' },
  { value: 'meeting', label: 'جلسه', icon: '🤝' },
  { value: 'email', label: 'ایمیل', icon: '✉️' },
  { value: 'followup', label: 'پیگیری', icon: '🔔' },
]

const ACTIVITY_ICONS = {
  call: '📞',
  note: '📝',
  meeting: '🤝',
  email: '✉️',
  followup: '🔔',
}

export default function LeadDetail() {
  const { id } = useParams()

  const [lead, setLead] = useState(null)
  const [activities, setActivities] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [activityType, setActivityType] = useState('note')
  const [description, setDescription] = useState('')
  const [dueDate, setDueDate] = useState('')
  const [saving, setSaving] = useState(false)

  async function loadAll() {
    try {
      const [leadRes, actRes] = await Promise.all([
        api.get(`/crm/leads/${id}/`),
        api.get(`/crm/leads/${id}/activities/`),
      ])
      setLead(leadRes.data)
      setActivities(
        Array.isArray(actRes.data) ? actRes.data : actRes.data.results || []
      )
    } catch (err) {
      setError('خطا در دریافت اطلاعات سرنخ')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadAll()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id])

  async function handleAddActivity(e) {
    e.preventDefault()
    if (!description.trim()) return
    setSaving(true)
    try {
      await api.post(`/crm/leads/${id}/activities/`, {
        activity_type: activityType,
        description,
        due_date: dueDate ? new Date(dueDate).toISOString() : null,
        is_done: false,
      })
      setDescription('')
      setActivityType('note')
      setDueDate('')
      await loadAll()
    } catch (err) {
      alert('خطا در ثبت فعالیت')
    } finally {
      setSaving(false)
    }
  }

  async function toggleDone(act) {
    try {
      await api.patch(`/crm/activities/${act.id}/`, {
        is_done: !act.is_done,
      })
      await loadAll()
    } catch (err) {
      alert('خطا در تغییر وضعیت')
    }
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
        <div className="max-w-4xl mx-auto bg-red-50 border border-red-200 text-red-700 rounded-lg p-4">
          {error || 'سرنخ یافت نشد'}
        </div>
        <div className="max-w-4xl mx-auto mt-4">
          <Link to="/dashboard" className="text-blue-600 hover:underline">
            ← بازگشت به داشبورد
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-slate-100" dir="rtl">
      <header className="bg-white shadow-sm">
        <div className="max-w-4xl mx-auto px-4 py-3 flex items-center justify-between">
          <Link to="/dashboard" className="text-sm text-blue-600 hover:underline">
            ← بازگشت به داشبورد
          </Link>
          <h1 className="text-lg font-bold text-slate-900">جزئیات سرنخ</h1>
          <div></div>
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-4 py-6 space-y-6">
        <div className="bg-white rounded-xl shadow-sm p-6">
          <div className="flex items-start justify-between mb-4">
            <div>
              <h2 className="text-xl font-bold text-slate-900">{lead.title}</h2>
              <p className="text-sm text-slate-500 mt-1">{lead.contact_name}</p>
            </div>
            <span
              className={`inline-block px-3 py-1 rounded-full text-sm ${
                STATUS_COLORS[lead.status] || 'bg-slate-100 text-slate-700'
              }`}
            >
              {STATUS_LABELS[lead.status] || lead.status}
            </span>
          </div>

          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span className="text-slate-500">موبایل:</span>
              <span className="mr-2 font-medium" dir="ltr">
                {lead.phone}
              </span>
            </div>
            <div>
              <span className="text-slate-500">منبع:</span>
              <span className="mr-2 font-medium">{lead.source || '—'}</span>
            </div>
            <div className="col-span-2">
              <span className="text-slate-500">یادداشت:</span>
              <p className="mt-1 text-slate-700 whitespace-pre-wrap">
                {lead.notes || '—'}
              </p>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-xl shadow-sm p-6">
          <h3 className="text-lg font-semibold text-slate-900 mb-4">
            ثبت فعالیت / پیگیری جدید
          </h3>
          <form onSubmit={handleAddActivity} className="space-y-3">
            <div className="flex flex-wrap gap-2">
              {ACTIVITY_TYPES.map((t) => (
                <button
                  key={t.value}
                  type="button"
                  onClick={() => setActivityType(t.value)}
                  className={`px-3 py-1.5 rounded-lg text-sm border transition-colors ${
                    activityType === t.value
                      ? 'bg-blue-600 text-white border-blue-600'
                      : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-50'
                  }`}
                >
                  {t.icon} {t.label}
                </button>
              ))}
            </div>

            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
              placeholder="توضیحات فعالیت را بنویسید..."
              className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              required
            />

            <div className="flex flex-col md:flex-row md:items-end gap-3">
              <div className="flex-1">
                <label className="block text-sm text-slate-700 mb-1">
                  تاریخ سررسید (اختیاری)
                </label>
                <input
                  type="datetime-local"
                  value={dueDate}
                  onChange={(e) => setDueDate(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <button
                type="submit"
                disabled={saving || !description.trim()}
                className="bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white text-sm font-medium px-4 py-2 rounded-lg h-[42px]"
              >
                {saving ? 'در حال ذخیره...' : 'ثبت'}
              </button>
            </div>
          </form>
        </div>

        <div className="bg-white rounded-xl shadow-sm p-6">
          <h3 className="text-lg font-semibold text-slate-900 mb-4">
            تاریخچه فعالیت‌ها ({activities.length})
          </h3>

          {activities.length === 0 ? (
            <p className="text-slate-500 text-center py-8">
              هنوز فعالیتی ثبت نشده است.
            </p>
          ) : (
            <div className="space-y-3">
              {activities.map((act) => {
                const isOverdue =
                  act.due_date &&
                  !act.is_done &&
                  new Date(act.due_date) < new Date()
                return (
                  <div
                    key={act.id}
                    className={`flex gap-3 p-3 border rounded-lg ${
                      act.is_done
                        ? 'border-green-200 bg-green-50/50'
                        : isOverdue
                        ? 'border-red-300 bg-red-50/50'
                        : 'border-slate-200 hover:bg-slate-50'
                    }`}
                  >
                    <div className="text-2xl">
                      {ACTIVITY_ICONS[act.activity_type] || '📝'}
                    </div>
                    <div className="flex-1">
                      <div className="flex items-center justify-between mb-1 flex-wrap gap-2">
                        <div className="flex items-center gap-2">
                          <span className="font-medium text-slate-900">
                            {act.activity_type_display}
                          </span>
                          {act.is_done && (
                            <span className="text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded-full">
                              ✅ انجام شد
                            </span>
                          )}
                          {isOverdue && (
                            <span className="text-xs bg-red-100 text-red-700 px-2 py-0.5 rounded-full">
                              ⚠️ عقب‌افتاده
                            </span>
                          )}
                        </div>
                        <span className="text-xs text-slate-500">
                          {new Date(act.created_at).toLocaleString('fa-IR')}
                        </span>
                      </div>
                      <p className="text-sm text-slate-700 whitespace-pre-wrap">
                        {act.description}
                      </p>
                      <div className="flex items-center justify-between mt-2 flex-wrap gap-2">
                        <div className="text-xs text-slate-500">
                          ثبت توسط: {act.created_by_name}
                          {act.due_date && (
                            <>
                              {' · '}
                              سررسید:{' '}
                              <span
                                className={isOverdue ? 'text-red-600 font-medium' : ''}
                              >
                                {new Date(act.due_date).toLocaleString('fa-IR')}
                              </span>
                            </>
                          )}
                        </div>
                        <button
                          onClick={() => toggleDone(act)}
                          className={`text-xs px-3 py-1 rounded-lg border transition-colors ${
                            act.is_done
                              ? 'bg-white border-slate-300 text-slate-600 hover:bg-slate-100'
                              : 'bg-green-600 border-green-600 text-white hover:bg-green-700'
                          }`}
                        >
                          {act.is_done ? 'بازگشت به در جریان' : 'انجام شد'}
                        </button>
                      </div>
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