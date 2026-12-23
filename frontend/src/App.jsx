import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import Login from './pages/Login'
import Register from './pages/Register'
import Join from './pages/Join'
import Dashboard from './pages/Dashboard'
import LeadDetail from './pages/LeadDetail'
import Team from './pages/Team'
import Profile from './pages/Profile'
import RolesSettings from './pages/RolesSettings'
import PortalLogin from './pages/portal/PortalLogin'
import PortalDashboard from './pages/portal/PortalDashboard'
import PortalProjectDetail from './pages/portal/PortalProjectDetail'

function RequireAuth({ children }) {
  const token = localStorage.getItem('access')
  if (!token) {
    return <Navigate to="/login" replace />
  }
  return children
}

function RequireClientAuth({ children }) {
  const token = localStorage.getItem('client_access')
  if (!token) {
    return <Navigate to="/portal/login" replace />
  }
  return children
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Team routes */}
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/join" element={<Join />} />
        <Route
          path="/dashboard"
          element={
            <RequireAuth>
              <Dashboard />
            </RequireAuth>
          }
        />
        <Route
          path="/leads/:id"
          element={
            <RequireAuth>
              <LeadDetail />
            </RequireAuth>
          }
        />
        <Route
          path="/team"
          element={
            <RequireAuth>
              <Team />
            </RequireAuth>
          }
        />
        <Route
          path="/profile"
          element={
            <RequireAuth>
              <Profile />
            </RequireAuth>
          }
        />
        <Route
          path="/settings/roles"
          element={
            <RequireAuth>
              <RolesSettings />
            </RequireAuth>
          }
        />

        {/* Portal (Client) routes */}
        <Route path="/portal/login" element={<PortalLogin />} />
        <Route
          path="/portal"
          element={
            <RequireClientAuth>
              <PortalDashboard />
            </RequireClientAuth>
          }
        />
        <Route
          path="/portal/project/:code"
          element={
            <RequireClientAuth>
              <PortalProjectDetail />
            </RequireClientAuth>
          }
        />

        {/* Default */}
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </BrowserRouter>
  )
}