import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import api from '../api/client'

const STATUS = [
  { value: 'new', label: 'جدید' },
  { value: 'contacted', label: 'تماس گرفته' },
  { value: 'qualified', label: 'واجد شرایط' },
  { value: 'lost', label: 'از دست رفته' },
]

const EMPTY = {
  title: '', contact_name: '', phone: '', source: '',
  status: 'new', notes: '', contract_number: '',
  progress_percent: 0, start_date: '', end_date: '',
}

export default function LeadForm() {
  const { id } = useParams()
  const isEdit = Boolean(id)
  const [form, setForm] = useState(EMPTY)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const navigate = useNavigate()

  useEffect(() => {
    if (!isEdit) return
    api.get(`/crm/leads/${id}/`)
      .then(({ data }) => setForm({
        ...EMPTY,
        ...data,
        start_date: data.start_date || '',
        end_date: data.end_date || '',
      }))
      .catch(() => setError('سرنخ یافت نشد'))
  }, [id, isEdit])

  function set(k, v) {
    setForm((f) => ({ ...f, [k]: v }))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      const leadFields = {
        title: form.title,
        contact_name: form.contact_name,
        phone: form.phone,
        source: form.source,
        status: form.status,
        notes: form.notes,
      }
      const payload = isEdit ? {
        ...leadFields,
        contract_number: form.contract_number,
        progress_percent: Number(form.progress_percent) || 0,
        start_date: form.start_date || null,
        end_date: form.end_date || null,
      } : leadFields
      if (isEdit) {
        await api.patch(`/crm/leads/${id}/`, payload)
        navigate(`/leads/${id}`)
      } else {
        const { data } = await api.post('/crm/leads/', payload)
        navigate(`/leads/${data.id}`)
      }
    } catch (err) {
      const d = err.response?.data
      setError(d ? JSON.stringify(d) : 'ذخیره ناموفق بود')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div dir="rtl" className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-2xl mx-auto bg-white p-6 rounded-2xl shadow-sm">
        <h1 className="text-xl font-bold mb-6">
          {isEdit ? 'ویرایش سرنخ' : 'سرنخ جدید'}
        </h1>

        <form onSubmit={handleSubmit} className="grid gap-4">
          <div>
            <label className="block text-sm mb-1">عنوان *</label>
            <input required value={form.title} onChange={(e) => set('title', e.target.value)}
              className="w-full border rounded-lg px-3 py-2" />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm mb-1">نام تماس *</label>
              <input required value={form.contact_name} onChange={(e) => set('contact_name', e.target.value)}
                className="w-full border rounded-lg px-3 py-2" />
            </div>
            <div>
              <label className="block text-sm mb-1">موبایل *</label>
              <input required value={form.phone} onChange={(e) => set('phone', e.target.value)}
                className="w-full border rounded-lg px-3 py-2" dir="ltr" />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm mb-1">منبع</label>
              <input value={form.source} onChange={(e) => set('source', e.target.value)}
                className="w-full border rounded-lg px-3 py-2" />
            </div>
            <div>
              <label className="block text-sm mb-1">وضعیت</label>
              <select value={form.status} onChange={(e) => set('status', e.target.value)}
                className="w-full border rounded-lg px-3 py-2">
                {STATUS.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
              </select>
            </div>
          </div>

          {isEdit && (<>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm mb-1">شماره قرارداد</label>
              <input value={form.contract_number} onChange={(e) => set('contract_number', e.target.value)}
                className="w-full border rounded-lg px-3 py-2" />
            </div>
            <div>
              <label className="block text-sm mb-1">درصد پیشرفت</label>
              <input type="number" min="0" max="100" value={form.progress_percent}
                onChange={(e) => set('progress_percent', e.target.value)}
                className="w-full border rounded-lg px-3 py-2" dir="ltr" />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm mb-1">تاریخ شروع</label>
              <input type="date" value={form.start_date} onChange={(e) => set('start_date', e.target.value)}
                className="w-full border rounded-lg px-3 py-2" dir="ltr" />
            </div>
            <div>
              <label className="block text-sm mb-1">تاریخ پایان</label>
              <input type="date" value={form.end_date} onChange={(e) => set('end_date', e.target.value)}
                className="w-full border rounded-lg px-3 py-2" dir="ltr" />
            </div>
          </div>
          </>)}

          <div>
            <label className="block text-sm mb-1">یادداشت</label>
            <textarea rows={3} value={form.notes} onChange={(e) => set('notes', e.target.value)}
              className="w-full border rounded-lg px-3 py-2" />
          </div>

          {error && <p className="text-red-600 text-sm">{error}</p>}

          <div className="flex gap-3">
            <button type="submit" disabled={busy}
              className="px-6 py-2 rounded-lg text-white font-bold disabled:opacity-50"
              style={{ background: 'var(--brand)' }}>
              {busy ? 'در حال ذخیره...' : 'ذخیره'}
            </button>
            <button type="button" onClick={() => navigate(-1)}
              className="px-6 py-2 rounded-lg border">
              انصراف
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}