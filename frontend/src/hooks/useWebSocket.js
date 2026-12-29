import { useEffect } from 'react'
import { useWebSocketContext } from '../contexts/WebSocketContext'

/** S'abonne aux messages du flux temps réel (connexion unique, partagée via le contexte). */
export default function useWebSocket(onMessage) {
  const { connected, subscribe } = useWebSocketContext()

  useEffect(() => {
    if (!onMessage) return undefined
    return subscribe(onMessage)
  }, [onMessage, subscribe])

  return { connected }
}
