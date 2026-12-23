import { Link } from 'react-router-dom'

const STATUS_LABEL = {
  new: 'جدید',
  contacted: 'تماس گرفته',
  qualified: 'واجد شرایط',
  lost: 'از دست رفته',
}

const STATUS_STYLE = {
  new: 'bg-blue-50 text-blue-700',
  contacted: 'bg-amber-50 text-amber-700',
  qualified: 'bg-emerald-50 text-emerald-700',
  lost: 'bg-red-50 text-red-700',
}

export default function LeadsTable({ leads }) {
  return (
    <div className="bg-white rounded-2xl shadow-sm overflow-hidden">
      <div className="px-5 py-4 border-b flex justify-between items-center">
        <h2 className="font-bold text-gray-800">سرنخ‌های اخیر</h2>
        <Link to="/" className="text-xs text-gray-500 hover:text-gray-800">مشاهده همه</Link>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 text-gray-500 text-xs">
            <tr>
              <th className="text-right px-4 py-3 font-medium">کد</th>
              <th className="text-right px-4 py-3 font-medium">عنوان</th>
              <th className="text-right px-4 py-3 font-medium">تماس</th>
              <th className="text-right px-4 py-3 font-medium">وضعیت</th>
              <th className="text-right px-4 py-3 font-medium">پیشرفت</th>
              <th className="text-right px-4 py-3 font-medium">تاریخ</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {leads.map((l) => (
              <tr key={l.id} className="hover:bg-gray-50">
                <td className="px-4 py-3 text-xs text-gray-500 font-mono" dir="ltr">{l.code}</td>
                <td className="px-4 py-3">
                  <Link to={`/leads/${l.id}`} className="font-medium text-gray-800 hover:underline">
                    {l.title}
                  </Link>
                </td>
                <td className="px-4 py-3 text-gray-600">
                  {l.contact_name}
                  <span className="block text-xs text-gray-400" dir="ltr">{l.phone}</span>
                </td>
                <td className="px-4 py-3">
                  <span className={`px-2 py-1 rounded text-xs ${STATUS_STYLE[l.status] || 'bg-gray-100 text-gray-600'}`}>
                    {STATUS_LABEL[l.status] || l.status}
                  </span>
                </td>
                <td className="px-4 py-3">
                  <div className="flex items-center gap-2">
                    <div className="w-16 h-1.5 bg-gray-100 rounded-full overflow-hidden">
                      <div className="h-full rounded-full" style={{ width: `${l.progress_percent}%`, background: 'var(--brand)' }} />
                    </div>
                    <span className="text-xs text-gray-500" dir="ltr">{l.progress_percent}%</span>
                  </div>
                </td>
                <td className="px-4 py-3 text-xs text-gray-400" dir="ltr">
                  {new Date(l.created_at).toLocaleDateString('fa-IR')}
                </td>
              </tr>
            ))}
            {leads.length === 0 && (
              <tr><td colSpan={6} className="px-4 py-8 text-center text-gray-400">سرنخی نیست</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}