import { useState } from 'react'
import { FlaskConical, Zap, RefreshCw, Trash2, CheckCircle } from 'lucide-react'
import { testAPI, getErrorMessage } from '../services/api'

export default function Simulation() {
  const [loading, setLoading] = useState({})
  const [results, setResults] = useState([])
  const [uid, setUid] = useState('')

  const run = async (key, fn, label) => {
    setLoading(p => ({ ...p, [key]: true }))
    try {
      const { data } = await fn()
      setResults(p => [{ label, message: data.message || JSON.stringify(data), ok: true, time: new Date().toLocaleTimeString('fr-FR') }, ...p].slice(0, 20))
    } catch (e) {
      setResults(p => [{ label, message: getErrorMessage(e), ok: false, time: new Date().toLocaleTimeString('fr-FR') }, ...p].slice(0, 20))
    }
    setLoading(p => ({ ...p, [key]: false }))
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-3"><FlaskConical className="text-yellow-400" size={24} />Simulation</h1>
        <p className="text-gray-400 text-sm mt-1">Testez le système sans l'ESP32 physique</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="card">
          <h3 className="text-white font-semibold mb-2">Générer des articles</h3>
          <p className="text-gray-400 text-sm mb-4">Crée 5 articles de test avec des UIDs aléatoires dans la base de données.</p>
          <button onClick={() => run('stock', testAPI.genererStock, 'Génération stock')} disabled={loading.stock}
            className="w-full flex items-center justify-center gap-2 py-2.5 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 rounded-xl text-sm font-medium text-white transition-colors">
            {loading.stock ? <RefreshCw size={16} className="animate-spin" /> : <Zap size={16} />} Générer le stock
          </button>
        </div>

        <div className="card">
          <h3 className="text-white font-semibold mb-2">Simuler un scan RFID</h3>
          <p className="text-gray-400 text-sm mb-3">Publie un UID via MQTT, déclenche toute la chaîne de traitement.</p>
          <input value={uid} onChange={e => setUid(e.target.value.toUpperCase())} placeholder="UID (ex: 56C8F005) ou vide = aléatoire"
            maxLength={8} className="w-full bg-gray-800 border border-gray-700 rounded-xl px-3 py-2 text-white text-sm placeholder-gray-500 focus:outline-none focus:border-blue-500 mb-3 font-mono" />
          <button onClick={() => run('scan', () => testAPI.genererScan(uid || null), `Scan ${uid || 'aléatoire'}`)} disabled={loading.scan}
            className="w-full flex items-center justify-center gap-2 py-2.5 bg-green-600 hover:bg-green-500 disabled:opacity-50 rounded-xl text-sm font-medium text-white transition-colors">
            {loading.scan ? <RefreshCw size={16} className="animate-spin" /> : <Zap size={16} />} Simuler scan
          </button>
        </div>

        <div className="card border border-red-900/30">
          <h3 className="text-white font-semibold mb-2">Réinitialiser la base</h3>
          <p className="text-gray-400 text-sm mb-4">Supprime tous les articles, mouvements et alertes. Action irréversible.</p>
          <button onClick={() => { if (window.confirm('Confirmer la réinitialisation complète ?')) run('reset', testAPI.reset, 'Reset base') }} disabled={loading.reset}
            className="w-full flex items-center justify-center gap-2 py-2.5 bg-red-600/20 hover:bg-red-600 border border-red-700 disabled:opacity-50 rounded-xl text-sm font-medium text-red-400 hover:text-white transition-all">
            {loading.reset ? <RefreshCw size={16} className="animate-spin" /> : <Trash2 size={16} />} Réinitialiser
          </button>
        </div>
      </div>

      {results.length > 0 && (
        <div className="card">
          <h3 className="text-white font-semibold mb-4">Journal des opérations</h3>
          <div className="space-y-2">
            {results.map((r, i) => (
              <div key={i} className={`flex items-center gap-3 p-3 rounded-xl ${r.ok ? 'bg-green-900/10 border border-green-900/30' : 'bg-red-900/10 border border-red-900/30'}`}>
                <CheckCircle size={16} className={r.ok ? 'text-green-400' : 'text-red-400'} />
                <div className="flex-1">
                  <span className="text-white text-sm font-medium">{r.label}</span>
                  <span className="text-gray-400 text-sm ml-2">— {r.message}</span>
                </div>
                <span className="text-gray-600 text-xs">{r.time}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
