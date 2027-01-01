import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { Briefcase, Plus, Wrench } from 'lucide-react'
import api from '../api/client'
import { fetchAll } from '../lib/fetchAll'
import { useAuth } from '../context/AuthContext'
import { faNum, formatDateTime } from '../lib/format'
import {
  REPORT_STATUS_LABELS,
  REPORT_STATUS_STYLES,
  canWriteEngineering,
} from '../lib/engineering'
import {
  PROPOSAL_STATUS_LABELS,
  PROPOSAL_STATUS_STYLES,
  canReadCommercial,
  canWriteCommercial,
  proposalTitle,
} from '../lib/commercial'

const STATUS_LABELS = {
  new: 'جدید',
  contacted: 'تماس گرفته',
  qualified: 'واجد شرایط',
  lost: 'از دست رفته',
}

const STATUS_COLORS = {
  new: 'bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-blue-300',
  contacted: 'bg-yellow-100 text-yellow-700 dark:bg-yellow-900/40 dark:text-yellow-300',
  qualified: 'bg-green-100 text-green-700 dark:bg-green-900/40 dark:text-green-300',
  lost: 'bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-300',
}

const INQUIRY_QUAL_LABELS = {
  unassessed: 'ارزیابی‌نشده',
  eligible: 'واجد شرایط',
  ineligible: 'غیرواجد شرایط',
  needs_information: 'نیازمند اطلاعات',
}

const INQUIRY_TRACK_LABELS = {
  fast: 'مسیر سریع',
  detailed: 'مسیر تفصیلی',
}

const INQUIRY_TIER_LABELS = {
  high: 'زیاد',
  medium: 'متوسط',
  low: 'کم',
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
  const { user } = useAuth()

  const [lead, setLead] = useState(null)
  const [activities, setActivities] = useState([])
  const [sourceInquiry, setSourceInquiry] = useState(null)
  const [engineering, setEngineering] = useState(null)
  const [proposals, setProposals] = useState(null)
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
      // DEV-06: read-only source inquiry snapshot (if this lead came from an inquiry)
      try {
        const inqRes = await api.get('/crm/inquiries/', { params: { lead: id } })
        const rows = Array.isArray(inqRes.data) ? inqRes.data : inqRes.data.results || []
        setSourceInquiry(rows[0] || null)
      } catch {
        setSourceInquiry(null)
      }
    } catch {
      setError('خطا در دریافت اطلاعات سرنخ')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadAll()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id])

  useEffect(() => {
    let alive = true
    fetchAll('/engineering/assessments/', { lead: id })
      .then((rows) => {
        if (alive) setEngineering(rows)
      })
      .catch(() => {
        if (alive) setEngineering(null)
      })
    return () => { alive = false }
  }, [id])

  const canCreateEngineering = canWriteEngineering(user)
  const canReadCom = canReadCommercial(user)
  const canWriteCom = canWriteCommercial(user)

  useEffect(() => {
    if (!canReadCom) return undefined
    let alive = true
    fetchAll('/commercial/proposals/', { lead: id })
      .then((rows) => {
        if (alive) setProposals(rows)
      })
      .catch(() => {
        if (alive) setProposals(null)
      })
    return () => { alive = false }
  }, [id, canReadCom])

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
    } catch {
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
    } catch {
      alert('خطا در تغییر وضعیت')
    }
  }

  if (loading) {
    return (
      <div className="py-16 flex items-center justify-center text-sm">
        در حال بارگذاری...
      </div>
    )
  }

  if (error || !lead) {
    return (
      <div className="p-4 sm:p-6" dir="rtl">
        <div className="max-w-4xl mx-auto bg-red-50 dark:bg-red-900/30 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-400 rounded-lg p-4">
          {error || 'سرنخ یافت نشد'}
        </div>
        <div className="max-w-4xl mx-auto mt-4">
          <Link
            to="/dashboard"
            className="text-blue-600 dark:text-blue-400 hover:underline"
          >
            ← بازگشت به داشبورد
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div
      dir="rtl"
    >

      <main className="max-w-4xl mx-auto space-y-6">
        <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-6">
          <div className="flex items-start justify-between mb-4">
            <div>
              <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
                {lead.title}
              </h2>
              <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
                {lead.contact_name}
              </p>
            </div>
            <span
              className={`inline-block px-3 py-1 rounded-full text-sm ${
                STATUS_COLORS[lead.status] ||
                'bg-slate-100 text-slate-700 dark:bg-slate-700 dark:text-slate-300'
              }`}
            >
              {STATUS_LABELS[lead.status] || lead.status}
            </span>
          </div>

          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span className="text-slate-500 dark:text-slate-400">موبایل:</span>
              <span
                className="mr-2 font-medium text-slate-900 dark:text-slate-100"
                dir="ltr"
              >
                {lead.phone}
              </span>
            </div>
            <div>
              <span className="text-slate-500 dark:text-slate-400">منبع:</span>
              <span className="mr-2 font-medium text-slate-900 dark:text-slate-100">
                {lead.source || '—'}
              </span>
            </div>
            <div className="col-span-2">
              <span className="text-slate-500 dark:text-slate-400">یادداشت:</span>
              <p className="mt-1 text-slate-700 dark:text-slate-300 whitespace-pre-wrap">
                {lead.notes || '—'}
              </p>
            </div>
          </div>
        </div>

        {sourceInquiry && (
          <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-6">
            <div className="flex items-start justify-between gap-3 mb-4 flex-wrap">
              <div>
                <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100">
                  ارزیابی اولیه درخواست
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                  منبع: درخواست <span dir="ltr">{sourceInquiry.reference}</span>
                </p>
              </div>
              <Link
                to={`/inquiries/${sourceInquiry.id}`}
                className="text-sm text-blue-600 dark:text-blue-400 hover:underline"
              >
                مشاهده درخواست ←
              </Link>
            </div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
              <div>
                <span className="text-slate-500 dark:text-slate-400">صلاحیت:</span>
                <span className="mr-2 font-medium text-slate-900 dark:text-slate-100">
                  {INQUIRY_QUAL_LABELS[sourceInquiry.qualification_status] || '—'}
                </span>
              </div>
              <div>
                <span className="text-slate-500 dark:text-slate-400">اولویت:</span>
                <span className="mr-2 font-medium text-slate-900 dark:text-slate-100">
                  {sourceInquiry.priority_tier
                    ? `${sourceInquiry.priority_score} (${INQUIRY_TIER_LABELS[sourceInquiry.priority_tier] || sourceInquiry.priority_tier})`
                    : '—'}
                </span>
              </div>
              <div>
                <span className="text-slate-500 dark:text-slate-400">پیچیدگی:</span>
                <span className="mr-2 font-medium text-slate-900 dark:text-slate-100">
                  {sourceInquiry.complexity_tier
                    ? `${sourceInquiry.complexity_score} (${INQUIRY_TIER_LABELS[sourceInquiry.complexity_tier] || sourceInquiry.complexity_tier})`
                    : '—'}
                </span>
              </div>
              <div>
                <span className="text-slate-500 dark:text-slate-400">مسیر:</span>
                <span className="mr-2 font-medium text-slate-900 dark:text-slate-100">
                  {INQUIRY_TRACK_LABELS[sourceInquiry.track] || '—'}
                </span>
              </div>
            </div>
            {sourceInquiry.ruleset_version && (
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-3">
                نسخه قواعد ارزیابی: {sourceInquiry.ruleset_version}
                {sourceInquiry.assessed_at
                  ? ` — ${new Date(sourceInquiry.assessed_at).toLocaleDateString('fa-IR')}`
                  : ''}
              </p>
            )}
          </div>
        )}

        {engineering !== null && (
          <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-6">
            <div className="flex items-start justify-between gap-3 mb-4 flex-wrap">
              <div>
                <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                  <Wrench size={18} aria-hidden="true" />
                  ارزیابی‌های مهندسی ({faNum(engineering.length)})
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                  ارزیابی‌های فنی متصل به این سرنخ
                </p>
              </div>
              {canCreateEngineering && (
                <Link
                  to={`/engineering?new=1&lead=${lead.id}`}
                  className="ui-btn ui-btn-ghost min-h-9 py-1 px-3 text-xs"
                >
                  <Plus size={14} aria-hidden="true" />
                  ایجاد ارزیابی مهندسی
                </Link>
              )}
            </div>
            {engineering.length === 0 ? (
              <p className="text-sm text-slate-500 dark:text-slate-400 text-center py-4">
                هنوز ارزیابی مهندسی برای این سرنخ ثبت نشده است.
              </p>
            ) : (
              <div className="space-y-2">
                {engineering.map((item) => (
                  <Link
                    key={item.id}
                    to={`/engineering/${item.id}`}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg px-3 py-2.5 border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700/50"
                    style={{ textDecoration: 'none' }}
                  >
                    <div className="min-w-0">
                      <div className="text-sm font-semibold text-slate-900 dark:text-slate-100">{item.title}</div>
                      <div className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                        مهندس مسئول: {item.responsible_engineer_name || '—'}
                        {' · '}
                        به‌روزرسانی: {formatDateTime(item.updated_at)}
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      {item.latest_report_version && (
                        <span className="text-[11px] text-slate-500 dark:text-slate-400">
                          نسخه {faNum(item.latest_report_version)}
                        </span>
                      )}
                      {item.latest_report_status ? (
                        <span className={`ui-chip ${REPORT_STATUS_STYLES[item.latest_report_status] || ''}`}>
                          {REPORT_STATUS_LABELS[item.latest_report_status] || item.latest_report_status}
                        </span>
                      ) : (
                        <span className="text-[11px] text-slate-500 dark:text-slate-400">بدون گزارش</span>
                      )}
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </div>
        )}

        {proposals !== null && (
          <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-6">
            <div className="flex items-start justify-between gap-3 mb-4 flex-wrap">
              <div>
                <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                  <Briefcase size={18} aria-hidden="true" />
                  پیشنهادهای تجاری ({faNum(proposals.length)})
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                  پیشنهادهای تجاری متصل به این سرنخ
                </p>
              </div>
              {canWriteCom && (
                <Link
                  to={`/commercial?new=1&lead=${lead.id}`}
                  className="ui-btn ui-btn-ghost min-h-9 py-1 px-3 text-xs"
                >
                  <Plus size={14} aria-hidden="true" />
                  ایجاد پیشنهاد تجاری
                </Link>
              )}
            </div>
            {proposals.length === 0 ? (
              <p className="text-sm text-slate-500 dark:text-slate-400 text-center py-4">
                هنوز پیشنهاد تجاری برای این سرنخ ثبت نشده است.
              </p>
            ) : (
              <div className="space-y-2">
                {proposals.map((item) => (
                  <Link
                    key={item.id}
                    to={`/commercial/proposals/${item.id}`}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-lg px-3 py-2.5 border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700/50"
                    style={{ textDecoration: 'none' }}
                  >
                    <div className="min-w-0">
                      <div className="text-sm font-semibold text-slate-900 dark:text-slate-100">{proposalTitle(item)}</div>
                      <div className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                        نسخه‌ها: {faNum(item.versions_count || 0)}
                        {' · '}
                        ایجاد: {formatDateTime(item.created_at)}
                      </div>
                    </div>
                    <span className={`ui-chip ${PROPOSAL_STATUS_STYLES[item.status] || ''}`}>
                      {PROPOSAL_STATUS_LABELS[item.status] || item.status}
                    </span>
                  </Link>
                ))}
              </div>
            )}
          </div>
        )}

        <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-6">
          <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100 mb-4">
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
                      : 'bg-white dark:bg-slate-700 text-slate-700 dark:text-slate-300 border-slate-300 dark:border-slate-600 hover:bg-slate-50 dark:hover:bg-slate-600'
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
              className="w-full px-3 py-2 border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-slate-100 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              required
            />

            <div className="flex flex-col md:flex-row md:items-end gap-3">
              <div className="flex-1">
                <label className="block text-sm text-slate-700 dark:text-slate-300 mb-1">
                  تاریخ سررسید (اختیاری)
                </label>
                <input
                  type="datetime-local"
                  value={dueDate}
                  onChange={(e) => setDueDate(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700 text-slate-900 dark:text-slate-100 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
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

        <div className="bg-white dark:bg-slate-800 rounded-xl shadow-sm p-6">
          <h3 className="text-lg font-semibold text-slate-900 dark:text-slate-100 mb-4">
            تاریخچه فعالیت‌ها ({activities.length})
          </h3>

          {activities.length === 0 ? (
            <p className="text-slate-500 dark:text-slate-400 text-center py-8">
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
                        ? 'border-green-200 dark:border-green-800 bg-green-50/50 dark:bg-green-900/20'
                        : isOverdue
                        ? 'border-red-300 dark:border-red-700 bg-red-50/50 dark:bg-red-900/20'
                        : 'border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700/50'
                    }`}
                  >
                    <div className="text-2xl">
                      {ACTIVITY_ICONS[act.activity_type] || '📝'}
                    </div>
                    <div className="flex-1">
                      <div className="flex items-center justify-between mb-1 flex-wrap gap-2">
                        <div className="flex items-center gap-2">
                          <span className="font-medium text-slate-900 dark:text-slate-100">
                            {act.activity_type_display}
                          </span>
                          {act.is_done && (
                            <span className="text-xs bg-green-100 dark:bg-green-900/40 text-green-700 dark:text-green-300 px-2 py-0.5 rounded-full">
                              ✅ انجام شد
                            </span>
                          )}
                          {isOverdue && (
                            <span className="text-xs bg-red-100 dark:bg-red-900/40 text-red-700 dark:text-red-300 px-2 py-0.5 rounded-full">
                              ⚠️ عقب‌افتاده
                            </span>
                          )}
                        </div>
                        <span className="text-xs text-slate-500 dark:text-slate-400">
                          {new Date(act.created_at).toLocaleString('fa-IR')}
                        </span>
                      </div>
                      <p className="text-sm text-slate-700 dark:text-slate-300 whitespace-pre-wrap">
                        {act.description}
                      </p>
                      <div className="flex items-center justify-between mt-2 flex-wrap gap-2">
                        <div className="text-xs text-slate-500 dark:text-slate-400">
                          ثبت توسط: {act.created_by_name}
                          {act.due_date && (
                            <>
                              {' · '}
                              سررسید:{' '}
                              <span
                                className={
                                  isOverdue
                                    ? 'text-red-600 dark:text-red-400 font-medium'
                                    : ''
                                }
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
                              ? 'bg-white dark:bg-slate-700 border-slate-300 dark:border-slate-600 text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-600'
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