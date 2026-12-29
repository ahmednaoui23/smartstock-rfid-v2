import { Navigate } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'

/** Redirige vers /login si non connecté ; vers / si le rôle n'est pas autorisé. */
export default function ProtectedRoute({ roles, children }) {
  const { user } = useAuth()
  if (!user) return <Navigate to="/login" replace />
  if (roles && !roles.includes(user.role)) return <Navigate to="/" replace />
  return children
}
