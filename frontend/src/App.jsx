import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import { useBranding } from './hooks/useBranding'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import LeadForm from './pages/LeadForm'
import LeadDetail from './pages/LeadDetail'
import Profile from './pages/Profile'
import Team from './pages/Team'
import RolesSettings from './pages/RolesSettings'
import Settings from './pages/Settings'
import Tasks from './pages/Tasks'
import AuditLogs from './pages/AuditLogs'

function Protected({ children }) {
  const { user, loading } = useAuth()
  useBranding()
  if (loading) return <div dir="rtl" className="p-8">در حال بارگذاری...</div>
  if (!user) return <Navigate to="/login" replace />
  return children
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/" element={<Protected><Dashboard /></Protected>} />
          <Route path="/dashboard" element={<Protected><Dashboard /></Protected>} />
          <Route path="/profile" element={<Protected><Profile /></Protected>} />
          <Route path="/team" element={<Protected><Team /></Protected>} />
          <Route path="/roles" element={<Protected><RolesSettings /></Protected>} />
          <Route path="/leads/new" element={<Protected><LeadForm /></Protected>} />
          <Route path="/leads/:id" element={<Protected><LeadDetail /></Protected>} />
          <Route path="/leads/:id/edit" element={<Protected><LeadForm /></Protected>} />
          <Route path="/tasks" element={<Protected><Tasks /></Protected>} />
          <Route path="/audit-logs" element={<Protected><AuditLogs /></Protected>} />
          <Route path="/settings" element={<Protected><Settings /></Protected>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}