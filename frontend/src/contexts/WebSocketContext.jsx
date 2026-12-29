import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react'
import { TOKEN_KEY } from '../services/api'
import { useAuth } from './AuthContext'

const WebSocketContext = createContext(null)
const MAX_DELAY_MS = 30000

/**
 * Une seule connexion WebSocket pour toute l'application, ouverte uniquement
 * quand l'utilisateur est connecté (le JWT est transmis à l'ouverture).
 */
export function WebSocketProvider({ children }) {
  const { user } = useAuth()
  const [connected, setConnected] = useState(false)
  const listeners = useRef(new Set())

  useEffect(() => {
    if (!user) return undefined

    let socket = null
    let retryTimer = null
    let attempts = 0
    let stopped = false

    const connect = () => {
      const token = localStorage.getItem(TOKEN_KEY)
      if (!token || stopped) return
      const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws'
      socket = new WebSocket(`${protocol}://${window.location.host}/ws/scans?token=${encodeURIComponent(token)}`)

      socket.onopen = () => { attempts = 0; setConnected(true) }
      socket.onmessage = (event) => {
        let msg
        try { msg = JSON.parse(event.data) } catch { return }
        listeners.current.forEach((fn) => fn(msg))
      }
      socket.onclose = () => {
        setConnected(false)
        if (stopped) return
        const delay = Math.min(1000 * 2 ** attempts, MAX_DELAY_MS)     // 1s, 2s, 4s ... 30s
        attempts += 1
        retryTimer = setTimeout(connect, delay)
      }
      socket.onerror = () => socket.close()
    }

    connect()
    return () => {
      stopped = true
      clearTimeout(retryTimer)
      if (socket) socket.close()
      setConnected(false)
    }
  }, [user])

  const subscribe = useCallback((fn) => {
    listeners.current.add(fn)
    return () => listeners.current.delete(fn)
  }, [])

  const value = useMemo(() => ({ connected, subscribe }), [connected, subscribe])
  return <WebSocketContext.Provider value={value}>{children}</WebSocketContext.Provider>
}

export function useWebSocketContext() {
  const ctx = useContext(WebSocketContext)
  if (!ctx) throw new Error('useWebSocketContext doit être utilisé dans <WebSocketProvider>')
  return ctx
}
