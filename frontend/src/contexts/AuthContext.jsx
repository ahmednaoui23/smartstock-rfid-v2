import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { authAPI, AUTH_LOGOUT_EVENT, TOKEN_KEY } from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY)
    setUser(null)
  }, [])

  // Restaure la session au chargement si un token valide est stocké.
  useEffect(() => {
    let cancelled = false
    const restore = async () => {
      if (!localStorage.getItem(TOKEN_KEY)) return setLoading(false)
      try {
        const { data } = await authAPI.me()
        if (!cancelled) setUser(data)
      } catch {
        localStorage.removeItem(TOKEN_KEY)
      } finally {
        if (!cancelled) setLoading(false)
      }
    }
    restore()
    return () => { cancelled = true }
  }, [])

  // L'intercepteur axios émet cet événement sur toute réponse 401.
  useEffect(() => {
    window.addEventListener(AUTH_LOGOUT_EVENT, logout)
    return () => window.removeEventListener(AUTH_LOGOUT_EVENT, logout)
  }, [logout])

  const login = useCallback(async (username, password) => {
    const { data } = await authAPI.login(username.trim(), password)
    localStorage.setItem(TOKEN_KEY, data.access_token)
    setUser({ username: data.username, role: data.role })
  }, [])

  const value = useMemo(() => ({ user, loading, login, logout }), [user, loading, login, logout])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth doit être utilisé dans <AuthProvider>')
  return ctx
}
