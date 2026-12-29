import { useEffect, useState } from 'react'
import { AlertCircle, X } from 'lucide-react'
import { API_ERROR_EVENT } from '../services/api'

/** Affiche les erreurs API (réseau, 5xx, 403...) au lieu de les laisser dans la console. */
export default function Toaster() {
  const [messages, setMessages] = useState([])

  useEffect(() => {
    const onError = (e) => {
      const text = e.detail
      setMessages((prev) => (prev.includes(text) ? prev : [...prev, text]))
      setTimeout(() => setMessages((prev) => prev.filter((m) => m !== text)), 6000)
    }
    window.addEventListener(API_ERROR_EVENT, onError)
    return () => window.removeEventListener(API_ERROR_EVENT, onError)
  }, [])

  if (messages.length === 0) return null
  return (
    <div className="fixed bottom-4 right-4 z-[100] space-y-2" role="alert">
      {messages.map((m) => (
        <div key={m} className="flex items-center gap-3 rounded-xl border border-red-500/30 bg-red-950/90 px-4 py-3 text-sm text-red-200 shadow-lg">
          <AlertCircle size={16} className="flex-shrink-0" />
          <span>{m}</span>
          <button type="button" aria-label="Fermer" onClick={() => setMessages((p) => p.filter((x) => x !== m))}>
            <X size={14} />
          </button>
        </div>
      ))}
    </div>
  )
}
