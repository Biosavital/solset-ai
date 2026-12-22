import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import api from '../api/client'

export default function Profile() {
  const navigate = useNavigate()

  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // Profile form
  const [fullName, setFullName] = useState('')
  const [phone, setPhone] = useState('')
  const [savingProfile, setSavingProfile] = useState(false)
  const [profileMsg, setProfileMsg] = useState('')
  const [profileErr, setProfileErr] = useState('')

  // Password form
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [savingPassword, setSavingPassword] = useState(false)
  const [passwordMsg, setPasswordMsg] = useState('')
  const [passwordErr, setPasswordErr] = useState('')

  useEffect(() => {
    async function load() {
      try {
        const res = await api.get('/profile/')
        setUser(res.data)
        setFullName(res.data.full_name || '')
        setPhone(res.data.phone || '')
      } catch (err) {
        setError('خطا در دریافت اطلاعات پروفایل')
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  async function handleSaveProfile(e) {
    e.preventDefault()
    setProfileMsg('')
    setProfileErr('')
    setSavingProfile(true)
    try {
      const res = await api.patch('/profile/', {
        full_name: fullName,
        phone,
      })
      setUser(res.data)
      setProfileMsg('اطلاعات با موفقیت ذخیره شد.')
      setTimeout(() => setProfileMsg(''), 3000)
    } catch (err) {
      setProfileErr('خطا در ذخیره اطلاعات')
    } finally {
      setSavingProfile(false)
    }
  }

  async function handleChangePassword(e) {
    e.preventDefault()
    setPasswordMsg('')
    setPasswordErr('')

    if (newPassword !== confirmPassword) {
      setPasswordErr('رمز جدید و تکرار آن یکسان نیستند.')
      return
    }
    if (newPassword.length < 8) {
      setPasswordErr('رمز جدید باید حداقل ۸ کاراکتر باشد.')
      return
    }

    setSavingPassword(true)
    try {
      const res = await api.post('/profile/change-password/', {
        current_password: currentPassword,
        new_password: newPassword,
      })
      // توکن‌های جدید را ذخیره کن (چون رمز عوض شده)
      if (res.data.access) {
        localStorage.setItem('access', res.data.access)
        localStorage.setItem('refresh', res.data.refresh)
      }
      setPasswordMsg('رمز عبور با موفقیت تغییر کرد.')
      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')
      setTimeout(() => setPasswordMsg(''), 4000)
    } catch (err) {
      const data = err.response?.data
      if (data?.current_password) {
        setPasswordErr(Array.isArray(data.current_password) ? data.current_password[0] : String(data.current_password))
      } else if (data?.new_password) {
        setPasswordErr(Array.isArray(data.new_password) ? data.new_password[0] : String(data.new_password))
      } else {
        setPasswordErr('خطا در تغییر رمز عبور')
      }
    } finally {
      setSavingPassword(false)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center text-white">
        در حال بارگذاری...
      </div>
    )
  }

  if (error || !user) {
    return (
      <div className="min-h-screen bg-slate-100 p-6" dir="rtl">
        <div className="max-w-3xl mx-auto bg-red-50 border border-red-200 text-red-700 rounded-lg p-4">
          {error || 'اطلاعات یافت نشد'}
        </div>
        <div className="max-w-3xl mx-auto mt-4">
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
        <div className="max-w-3xl mx-auto px-4 py-3 flex items-center justify-between">
          <Link to="/dashboard" className="text-sm text-blue-600 hover:underline">
            ← بازگشت به داشبورد
          </Link>
          <h1 className="text-lg font-bold text-slate-900">پروفایل کاربری</h1>
          <div></div>
        </div>
      </header>

      <main className="max-w-3xl mx-auto px-4 py-6 space-y-6">
        {/* اطلاعات ثابت */}
        <div className="bg-white rounded-xl shadow-sm p-6">
          <h2 className="text-lg font-semibold text-slate-900 mb-4">
            اطلاعات حساب
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
            <div>
              <div className="text-slate-500 mb-1">ایمیل</div>
              <div className="font-medium text-slate-900" dir="ltr">
                {user.email}
              </div>
            </div>
            <div>
              <div className="text-slate-500 mb-1">فضای کاری</div>
              <div className="font-medium text-slate-900">
                {user.tenant_name || '—'}
              </div>
            </div>
            <div>
              <div className="text-slate-500 mb-1">نقش</div>
              <div>
                {user.is_superuser ? (
                  <span className="inline-block px-2 py-0.5 rounded-full text-xs bg-purple-100 text-purple-700">
                    سوپریوزر
                  </span>
                ) : (
                  <span className="inline-block px-2 py-0.5 rounded-full text-xs bg-slate-100 text-slate-700">
                    عضو
                  </span>
                )}
              </div>
            </div>
          </div>
          <p className="text-xs text-slate-500 mt-4">
            ایمیل و فضای کاری قابل تغییر نیستند. برای تغییر، با مدیر سیستم تماس بگیرید.
          </p>
        </div>

        {/* ویرایش اطلاعات */}
        <div className="bg-white rounded-xl shadow-sm p-6">
          <h2 className="text-lg font-semibold text-slate-900 mb-4">
            ویرایش اطلاعات
          </h2>
          <form onSubmit={handleSaveProfile} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                نام کامل
              </label>
              <input
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                placeholder="مثلاً علی محمدی"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                شماره موبایل
              </label>
              <input
                type="text"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                dir="ltr"
                className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 text-left"
                placeholder="0912xxxxxxx"
              />
            </div>

            {profileErr && (
              <div className="bg-red-50 border border-red-200 text-red-700 text-sm rounded-lg p-3">
                {profileErr}
              </div>
            )}
            {profileMsg && (
              <div className="bg-green-50 border border-green-200 text-green-700 text-sm rounded-lg p-3">
                ✅ {profileMsg}
              </div>
            )}

            <div className="flex justify-end">
              <button
                type="submit"
                disabled={savingProfile}
                className="bg-blue-600 hover:bg-blue-700 disabled:bg-blue-400 text-white text-sm font-medium px-4 py-2 rounded-lg"
              >
                {savingProfile ? 'در حال ذخیره...' : 'ذخیره تغییرات'}
              </button>
            </div>
          </form>
        </div>

        {/* تغییر رمز */}
        <div className="bg-white rounded-xl shadow-sm p-6">
          <h2 className="text-lg font-semibold text-slate-900 mb-4">
            تغییر رمز عبور
          </h2>
          <form onSubmit={handleChangePassword} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                رمز فعلی
              </label>
              <input
                type="password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                dir="ltr"
                className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 text-left"
                required
              />
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  رمز جدید (حداقل ۸ کاراکتر)
                </label>
                <input
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  dir="ltr"
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 text-left"
                  required
                  minLength={8}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  تکرار رمز جدید
                </label>
                <input
                  type="password"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  dir="ltr"
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 text-left"
                  required
                  minLength={8}
                />
              </div>
            </div>

            {passwordErr && (
              <div className="bg-red-50 border border-red-200 text-red-700 text-sm rounded-lg p-3">
                {passwordErr}
              </div>
            )}
            {passwordMsg && (
              <div className="bg-green-50 border border-green-200 text-green-700 text-sm rounded-lg p-3">
                ✅ {passwordMsg}
              </div>
            )}

            <div className="flex justify-end">
              <button
                type="submit"
                disabled={savingPassword}
                className="bg-indigo-600 hover:bg-indigo-700 disabled:bg-indigo-400 text-white text-sm font-medium px-4 py-2 rounded-lg"
              >
                {savingPassword ? 'در حال تغییر...' : 'تغییر رمز'}
              </button>
            </div>
          </form>
        </div>
      </main>
    </div>
  )
}