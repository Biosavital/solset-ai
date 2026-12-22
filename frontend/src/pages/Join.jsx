import { useEffect, useState } from 'react'
import { useSearchParams, Link, useNavigate } from 'react-router-dom'
import api from '../api/client'

export default function Join() {
  const [searchParams] = useSearchParams()
  const code = searchParams.get('code') || ''
  const navigate = useNavigate()

  const [invitation, setInvitation] = useState(null)
  const [loading, setLoading] = useState(true)
  const [lookupError, setLookupError] = useState('')

  const [form, setForm] = useState({ full_name: '', password: '' })
  const [submitError, setSubmitError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    async function lookup() {
      if (!code) {
        setLookupError('کد دعوت در لینک وجود ندارد.')
        setLoading(false)
        return
      }
      try {
        const res = await api.get(`/invitations/lookup/?code=${encodeURIComponent(code)}`)
        setInvitation(res.data)
      } catch (err) {
        setLookupError(err.response?.data?.detail || 'دعوت‌نامه نامعتبر است.')
      } finally {
        setLoading(false)
      }
    }
    lookup()
  }, [code])

  async function handleSubmit(e) {
    e.preventDefault()
    setSubmitError('')
    setSubmitting(true)
    try {
      const res = await api.post('/register/', {
        email: invitation.email,
        full_name: form.full_name,
        password: form.password,
        invite_code: code,
      })
      localStorage.setItem('access', res.data.access)
      localStorage.setItem('refresh', res.data.refresh)
      navigate('/dashboard')
    } catch (err) {
      const data = err.response?.data
      if (data && typeof data === 'object') {
        const firstKey = Object.keys(data)[0]
        const msg = data[firstKey]
        setSubmitError(Array.isArray(msg) ? msg[0] : String(msg))
      } else {
        setSubmitError('ثبت‌نام ناموفق بود.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center text-white">
        در حال بررسی دعوت‌نامه...
      </div>
    )
  }

  if (lookupError || !invitation) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 flex items-center justify-center p-4">
        <div className="w-full max-w-md bg-white rounded-2xl shadow-2xl p-8 text-center">
          <div className="text-4xl mb-4">⚠️</div>
          <h1 className="text-xl font-bold text-slate-900 mb-2">دعوت‌نامه نامعتبر</h1>
          <p className="text-slate-600 mb-6">{lookupError}</p>
          <Link to="/login" className="text-blue-600 hover:underline">
            بازگشت به صفحه ورود
          </Link>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-white rounded-2xl shadow-2xl p-8">
        <div className="text-center mb-6">
          <h1 className="text-2xl font-bold text-slate-900">Solset AI</h1>
          <p className="text-slate-500 mt-2">
            دعوت به فضای کاری{' '}
            <span className="font-semibold text-blue-600">{invitation.tenant_name}</span>
          </p>
        </div>

        <div className="bg-blue-50 border border-blue-200 rounded-lg p-3 mb-4 text-sm text-slate-700">
          ایمیل دعوت‌شده:{' '}
          <span dir="ltr" className="font-medium">{invitation.email}</span>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">نام کامل</label>
            <input
              type="text"
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              required
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              رمز عبور (حداقل ۸ کاراکتر)
            </label>
            <input
              type="password"
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              dir="ltr"
              className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 text-left"
              required
              minLength={8}
            />
          </div>

          {submitError && (
            <div className="bg-red-50 border border-red-200 text-red-700 text-sm rounded-lg p-3">
              {submitError}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white font-semibold py-2.5 rounded-lg transition-colors"
          >
            {submitting ? 'در حال عضویت...' : 'عضویت در فضای کاری'}
          </button>
        </form>

        <div className="text-center mt-4 text-sm text-slate-500">
          <Link to="/login" className="text-blue-600 hover:underline">
            بازگشت به صفحه ورود
          </Link>
        </div>
      </div>
    </div>
  )
}