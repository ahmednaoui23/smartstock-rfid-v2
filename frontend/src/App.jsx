import { Navigate, Outlet, Route, Routes } from 'react-router-dom'
import Sidebar from './components/layout/Sidebar'
import ProtectedRoute from './components/ProtectedRoute'
import Toaster from './components/Toaster'
import Dashboard from './pages/Dashboard'
import Articles from './pages/Articles'
import Alertes from './pages/Alertes'
import Historique from './pages/Historique'
import Emplacements from './pages/Emplacements'
import Assistant from './pages/Assistant'
import Simulation from './pages/Simulation'
import Login from './pages/Login'
import { useAuth } from './contexts/AuthContext'
import { useWebSocketContext } from './contexts/WebSocketContext'

function AppLayout() {
  const { user, logout } = useAuth()
  const { connected } = useWebSocketContext()
  return (
    <div className="flex min-h-screen" style={{ background: '#0f1520' }}>
      <Sidebar connected={connected} user={user} onLogout={logout} />
      <main className="ml-64 flex-1 p-8 overflow-auto">
        <Outlet />
      </main>
    </div>
  )
}

export default function App() {
  const { loading } = useAuth()

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: '#0f1520' }}>
        <p className="text-gray-300 text-sm">Chargement...</p>
      </div>
    )
  }

  return (
    <>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route element={<ProtectedRoute><AppLayout /></ProtectedRoute>}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/articles" element={<Articles />} />
          <Route path="/alertes" element={<Alertes />} />
          <Route path="/historique" element={<Historique />} />
          <Route path="/emplacements" element={<Emplacements />} />
          <Route path="/assistant" element={<Assistant />} />
          <Route path="/simulation" element={<ProtectedRoute roles={['admin']}><Simulation /></ProtectedRoute>} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      <Toaster />
    </>
  )
}
