import { lazy, Suspense } from 'react'
import { BrowserRouter, Routes, Route, Navigate, Outlet } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import { BrandingProvider } from './hooks/useBranding'
import AppShell from './components/layout/AppShell'
import RoleGuard from './components/RoleGuard'
import RoleHome from './pages/RoleHome'
import Login from './pages/Login'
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
import InquiryPage from './pages/InquiryPage'

const SitesMapPage = lazy(() => import('./pages/SitesMapPage'))
const ProgramsPage = lazy(() => import('./pages/ProgramsPage'))
const InquiriesPage = lazy(() => import('./pages/InquiriesPage'))
const InquiryDetailPage = lazy(() => import('./pages/InquiryDetailPage'))
const EngineeringPage = lazy(() => import('./pages/EngineeringPage'))
const EngineeringDetailPage = lazy(() => import('./pages/EngineeringDetailPage'))
const CommercialPage = lazy(() => import('./pages/commercial/CommercialPage'))
const ProposalDetailPage = lazy(() => import('./pages/commercial/ProposalDetailPage'))
const ContractDetailPage = lazy(() => import('./pages/commercial/ContractDetailPage'))

function PageLoading() {
  return (
    <div dir="rtl" className="p-8 text-center text-sm" style={{ color: 'var(--text-muted)' }}>
      در حال بارگذاری...
    </div>
  )
}

function Protected() {
  const { user, loading } = useAuth()
  if (loading) {
    return (
      <div dir="rtl" className="min-h-screen flex items-center justify-center" style={{ background: 'var(--surface-alt)', color: 'var(--text-muted)' }}>
        در حال بارگذاری...
      </div>
    )
  }
  if (!user) return <Navigate to="/login" replace />
  return <Outlet />
}

function guard(permission, element) {
  return <RoleGuard permission={permission}>{element}</RoleGuard>
}

function commercialGuard(element) {
  return (
    <RoleGuard anyOf={['can_manage_commercial']} roleCodes={['accountant']}>
      {element}
    </RoleGuard>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <BrandingProvider>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/join" element={<Join />} />
            <Route path="/inquiry" element={<InquiryPage />} />

            {/* Client portal (separate shell & token) */}
            <Route path="/portal/login" element={<PortalLogin />} />
            <Route path="/portal/projects" element={<PortalProjects />} />
            <Route path="/portal/projects/:code" element={<PortalProjectDetail />} />
            <Route path="/portal/projects/:code/tickets/:id" element={<PortalTicketDetailPage />} />
            <Route path="/portal" element={<Navigate to="/portal/projects" replace />} />

            {/* Internal app */}
            <Route element={<Protected />}>
              <Route element={<AppShell />}>
                <Route path="/" element={<RoleHome />} />
                <Route path="/dashboard" element={<RoleHome />} />
                <Route path="/profile" element={<Profile />} />
                <Route path="/team" element={guard('can_manage_users', <Team />)} />
                <Route path="/roles" element={guard('can_manage_roles', <RolesSettings />)} />
                <Route path="/leads/new" element={<RoleGuard anyOf={['can_create_project', 'can_edit_project']}><LeadForm /></RoleGuard>} />
                <Route path="/leads/:id" element={<RoleGuard anyOf={['can_create_project', 'can_edit_project']}><LeadDetail /></RoleGuard>} />
                <Route path="/leads/:id/edit" element={<RoleGuard anyOf={['can_edit_project', 'can_create_project']}><LeadForm /></RoleGuard>} />
                <Route path="/leads" element={<RoleGuard anyOf={['can_create_project', 'can_edit_project']}><LeadsPage /></RoleGuard>} />
                <Route path="/inquiries" element={<RoleGuard anyOf={['can_create_project', 'can_edit_project']}><Suspense fallback={<PageLoading />}><InquiriesPage /></Suspense></RoleGuard>} />
                <Route path="/inquiries/:id" element={<RoleGuard anyOf={['can_create_project', 'can_edit_project']}><Suspense fallback={<PageLoading />}><InquiryDetailPage /></Suspense></RoleGuard>} />
                <Route path="/tasks" element={<Tasks />} />
                <Route path="/audit-logs" element={guard('can_view_audit_log', <AuditLogs />)} />
                <Route path="/settings" element={guard('can_manage_roles', <Settings />)} />
                <Route path="/projects" element={guard('can_view_all_projects', <Projects />)} />
                <Route path="/projects/:code" element={guard('can_view_all_projects', <ProjectDetail />)} />
                <Route path="/sites" element={guard('can_view_all_projects', <Suspense fallback={<PageLoading />}><SitesMapPage /></Suspense>)} />
                <Route path="/programs" element={guard('can_view_all_projects', <Suspense fallback={<PageLoading />}><ProgramsPage /></Suspense>)} />
                <Route path="/engineering" element={guard('can_view_all_projects', <Suspense fallback={<PageLoading />}><EngineeringPage /></Suspense>)} />
                <Route path="/engineering/:id" element={guard('can_view_all_projects', <Suspense fallback={<PageLoading />}><EngineeringDetailPage /></Suspense>)} />
                <Route path="/commercial" element={commercialGuard(<Suspense fallback={<PageLoading />}><CommercialPage /></Suspense>)} />
                <Route path="/commercial/proposals/:id" element={commercialGuard(<Suspense fallback={<PageLoading />}><ProposalDetailPage /></Suspense>)} />
                <Route path="/commercial/contracts/:id" element={commercialGuard(<Suspense fallback={<PageLoading />}><ContractDetailPage /></Suspense>)} />
                <Route path="/tickets" element={<TicketsPage />} />
                <Route path="/tickets/:id" element={<TicketDetailPage />} />
                <Route path="/clients" element={guard('can_invite_client', <ClientsPage />)} />
                <Route path="/meetings" element={<MeetingsPage />} />
              </Route>
            </Route>

            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </AuthProvider>
      </BrandingProvider>
    </BrowserRouter>
  )
}
