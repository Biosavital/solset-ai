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
import PortalLogin from './pages/portal/PortalLogin'
import PortalProjects from './pages/portal/PortalProjects'
import PortalProjectDetail from './pages/portal/PortalProjectDetail'
import PortalTicketDetailPage from './pages/portal/PortalTicketDetailPage'
import Projects from './pages/Projects'
import ProjectDetail from './pages/ProjectDetail'
import TicketsPage from './pages/TicketsPage'
import LeadsPage from './pages/LeadsPage'
import ClientsPage from './pages/ClientsPage'
import MeetingsPage from './pages/MeetingsPage'
import TicketDetailPage from './pages/TicketDetailPage'
import Join from './pages/Join'
import RoleGuard from './components/RoleGuard'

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
          <Route path="/join" element={<Join />} />
          <Route path="/" element={<Protected><Dashboard /></Protected>} />
          <Route path="/dashboard" element={<Protected><Dashboard /></Protected>} />
          <Route path="/profile" element={<Protected><Profile /></Protected>} />
          <Route path="/team" element={<Protected><RoleGuard permission="can_manage_users"><Team /></RoleGuard></Protected>} />
          <Route path="/roles" element={<Protected><RoleGuard permission="can_manage_roles"><RolesSettings /></RoleGuard></Protected>} />
          <Route path="/leads/new" element={<Protected><LeadForm /></Protected>} />
          <Route path="/leads/:id" element={<Protected><LeadDetail /></Protected>} />
          <Route path="/leads/:id/edit" element={<Protected><LeadForm /></Protected>} />
          <Route path="/tasks" element={<Protected><Tasks /></Protected>} />
          <Route path="/audit-logs" element={<Protected><RoleGuard permission="can_view_audit_log"><AuditLogs /></RoleGuard></Protected>} />
          <Route path="/settings" element={<Protected><Settings /></Protected>} />
          <Route path="/projects" element={<Protected><Projects /></Protected>} />
          <Route path="/projects/:code" element={<Protected><ProjectDetail /></Protected>} />
          <Route path="/portal/login" element={<PortalLogin />} />
          <Route path="/portal/projects" element={<PortalProjects />} />
          <Route path="/portal/projects/:code" element={<PortalProjectDetail />} />
          <Route path="/portal/projects/:code/tickets/:id" element={<PortalTicketDetailPage />} />
          <Route path="/portal" element={<Navigate to="/portal/projects" replace />} />
          <Route path="/tickets" element={<Protected><TicketsPage /></Protected>} />
          <Route path="/tickets/:id" element={<Protected><TicketDetailPage /></Protected>} />
          <Route path="/leads" element={<Protected><LeadsPage /></Protected>} />
          <Route path="/clients" element={<Protected><RoleGuard permission="can_manage_users"><ClientsPage /></RoleGuard></Protected>} />
          <Route path="/meetings" element={<Protected><MeetingsPage /></Protected>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}