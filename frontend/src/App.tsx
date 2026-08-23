import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import type { ReactNode } from 'react'
import { AuthProvider, useAuth } from './auth'
import Layout from './components/Layout'
import Login from './pages/Login'
import Register from './pages/Register'
import CitizenHome from './pages/CitizenHome'
import NewGrievance from './pages/NewGrievance'
import GrievanceDetailPage from './pages/GrievanceDetailPage'
import OfficerDashboard from './pages/OfficerDashboard'
import AdminDashboard from './pages/AdminDashboard'
import Notifications from './pages/Notifications'
import Track from './pages/Track'

function Protected({ roles, children }: { roles?: string[]; children: ReactNode }) {
  const { user, loading } = useAuth()
  if (loading) return <p className="p-8 text-center text-slate-500">Loading…</p>
  if (!user) return <Navigate to="/login" replace />
  if (roles && !roles.includes(user.role)) return <Navigate to="/" replace />
  return <>{children}</>
}

function Home() {
  const { user, loading } = useAuth()
  if (loading) return <p className="p-8 text-center text-slate-500">Loading…</p>
  if (!user) return <Navigate to="/login" replace />
  if (user.role === 'CITIZEN') return <Navigate to="/citizen" replace />
  if (user.role === 'OFFICER') return <Navigate to="/officer" replace />
  return <Navigate to="/admin" replace />
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route
            element={
              <Protected>
                <Layout />
              </Protected>
            }
          >
            <Route path="/" element={<Home />} />
            <Route path="/citizen" element={<Protected roles={['CITIZEN']}><CitizenHome /></Protected>} />
            <Route path="/citizen/new" element={<Protected roles={['CITIZEN']}><NewGrievance /></Protected>} />
            <Route path="/track" element={<Track />} />
            <Route path="/grievances/:id" element={<GrievanceDetailPage />} />
            <Route
              path="/officer"
              element={
                <Protected roles={['OFFICER', 'DEPARTMENT_ADMIN']}>
                  <OfficerDashboard />
                </Protected>
              }
            />
            <Route
              path="/admin"
              element={
                <Protected roles={['DEPARTMENT_ADMIN', 'SUPER_ADMIN']}>
                  <AdminDashboard />
                </Protected>
              }
            />
            <Route path="/notifications" element={<Notifications />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
