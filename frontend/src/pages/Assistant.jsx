import { useState, useEffect, useRef } from 'react'
import { Send, Bot, User, Sparkles, RefreshCw } from 'lucide-react'
import { llmAPI, getErrorMessage } from '../services/api'

export default function Assistant() {
  const [messages, setMessages] = useState([
    { role: 'assistant', content: 'Bonjour ! Je suis votre assistant IA pour la gestion de stock DIVA. Posez-moi vos questions sur le stock, les articles, les alertes ou les mouvements.' }
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [suggestions, setSuggestions] = useState([])
  const bottomRef = useRef(null)

  useEffect(() => {
    llmAPI.getSuggestions().then(({ data }) => setSuggestions(data.suggestions || [])).catch(() => {})
  }, [])

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages])

  const envoyer = async (question) => {
    const q = question || input.trim()
    if (!q || loading) return
    setInput('')
    setMessages(prev => [...prev, { role: 'user', content: q }])
    setLoading(true)
    try {
      const { data } = await llmAPI.poserQuestion(q)
      setMessages(prev => [...prev, { role: 'assistant', content: data.reponse }])
    } catch (e) {
      setMessages(prev => [...prev, { role: 'assistant', content: `Désolé : ${getErrorMessage(e)}` }])
    }
    setLoading(false)
  }

  return (
    <div className="flex flex-col h-full space-y-4" style={{ height: 'calc(100vh - 8rem)' }}>
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-3"><Sparkles className="text-purple-400" size={24} />Assistant IA</h1>
        <p className="text-gray-400 text-sm mt-1">Posez vos questions en langage naturel sur le stock DIVA</p>
      </div>

      <div className="flex-1 card overflow-y-auto space-y-4 min-h-0">
        {messages.map((m, i) => (
          <div key={i} className={`flex gap-3 animate-fade-in ${m.role === 'user' ? 'flex-row-reverse' : ''}`}>
            <div className={`w-8 h-8 rounded-xl flex items-center justify-center flex-shrink-0 ${m.role === 'assistant' ? 'bg-purple-600' : 'bg-blue-600'}`}>
              {m.role === 'assistant' ? <Bot size={16} /> : <User size={16} />}
            </div>
            <div className={`max-w-[80%] p-4 rounded-2xl text-sm leading-relaxed ${m.role === 'assistant' ? 'bg-gray-800 text-gray-200' : 'bg-blue-600 text-white'}`}>
              {m.content}
            </div>
          </div>
        ))}
        {loading && (
          <div className="flex gap-3">
            <div className="w-8 h-8 rounded-xl bg-purple-600 flex items-center justify-center flex-shrink-0"><Bot size={16} /></div>
            <div className="bg-gray-800 p-4 rounded-2xl">
              <RefreshCw size={16} className="text-purple-400 animate-spin" />
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {suggestions.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {suggestions.slice(0, 4).map((s, i) => (
            <button key={i} onClick={() => envoyer(s)}
              className="text-xs bg-gray-800 hover:bg-gray-700 border border-gray-700 text-gray-300 px-3 py-2 rounded-xl transition-colors">
              {s}
            </button>
          ))}
        </div>
      )}

      <div className="flex gap-3">
        <input value={input} onChange={e => setInput(e.target.value)} onKeyDown={e => e.key === 'Enter' && envoyer()}
          placeholder="Posez votre question sur le stock..." disabled={loading}
          className="flex-1 bg-gray-800 border border-gray-700 rounded-xl px-4 py-3 text-white placeholder-gray-500 focus:outline-none focus:border-blue-500 text-sm disabled:opacity-50" />
        <button onClick={() => envoyer()} disabled={!input.trim() || loading}
          className="px-4 py-3 bg-blue-600 hover:bg-blue-500 disabled:opacity-40 rounded-xl text-white transition-colors">
          <Send size={18} />
        </button>
      </div>
    </div>
  )
}
