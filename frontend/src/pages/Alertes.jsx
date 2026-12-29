import { useState, useCallback } from 'react'
import { AlertTriangle, CheckCircle, Trash2, Sparkles, RefreshCw } from 'lucide-react'
import { alertesAPI } from '../services/api'
import usePolling from '../hooks/usePolling'

const TYPE_CONFIG = {
  rupture: { label: 'Rupture', class: 'badge-rupture', bg: 'border-red-900/50 bg-red-900/10' },
  stock_min: { label: 'Stock bas', class: 'badge-stock_min', bg: 'border-orange-900/50 bg-orange-900/10' },
  peremption_proche: { label: 'Péremption', class: 'badge-peremption', bg: 'border-purple-900/50 bg-purple-900/10' },
  tag_inconnu: { label: 'Tag inconnu', class: 'badge-stock_min', bg: 'border-blue-900/50 bg-blue-900/10' },
}

export default function Alertes() {
  const [alertes, setAlertes] = useState([])
  const [enrichies, setEnrichies] = useState([])
  const [loadingEnrichies, setLoadingEnrichies] = useState(false)
  const [showEnrichies, setShowEnrichies] = useState(false)

  const fetch = useCallback(async () => {
    try { const { data } = await alertesAPI.getAll(); setAlertes(data) } catch (e) { console.error(e) }
  }, [])

  usePolling(fetch, 8000)

  const resoudre = async (id) => {
    await alertesAPI.resoudre(id)
    fetch()
  }

  const supprimer = async (id) => {
    await alertesAPI.delete(id)
    fetch()
  }

  const fetchEnrichies = async () => {
    setLoadingEnrichies(true)
    setShowEnrichies(true)
    try { const { data } = await alertesAPI.getEnrichies(); setEnrichies(data) } catch (e) { console.error(e) }
    finally { setLoadingEnrichies(false) }
  }

  const actives = alertes.filter(a => !a.resolue)
  const resolues = alertes.filter(a => a.resolue)

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Alertes</h1>
          <p className="text-gray-400 text-sm mt-1">{actives.length} alerte(s) active(s)</p>
        </div>
        <button onClick={fetchEnrichies} disabled={loadingEnrichies}
          className="flex items-center gap-2 px-4 py-2 bg-purple-600 hover:bg-purple-500 disabled:opacity-50 rounded-xl text-sm font-medium text-white transition-colors">
          {loadingEnrichies ? <RefreshCw size={16} className="animate-spin" /> : <Sparkles size={16} />}
          Analyser avec IA
        </button>
      </div>

      {showEnrichies && enrichies.length > 0 && (
        <div className="space-y-3">
          <h3 className="text-purple-400 font-semibold flex items-center gap-2"><Sparkles size={16} /> Analyse IA des alertes actives</h3>
          {enrichies.map(a => (
            <div key={a.id} className="card border border-purple-900/40 bg-purple-900/5">
              <div className="flex items-start gap-3">
                <span className={`badge-${a.type_alerte} mt-0.5`}>{a.type_alerte}</span>
                <div className="flex-1">
                  <p className="text-white font-medium text-sm">{a.nom || a.uid_tag}</p>
                  {a.explication_llm && <p className="text-gray-300 text-sm mt-2">💡 {a.explication_llm}</p>}
                  {a.recommandation_llm && <p className="text-purple-300 text-sm mt-1">✅ {a.recommandation_llm}</p>}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="space-y-3">
        <h3 className="text-white font-semibold">Alertes actives ({actives.length})</h3>
        {actives.length === 0 && <div className="card text-center py-12"><CheckCircle size={40} className="text-green-400 mx-auto mb-3" /><p className="text-gray-400">Aucune alerte active</p></div>}
        {actives.map(a => {
          const cfg = TYPE_CONFIG[a.type_alerte] || { label: a.type_alerte, class: 'badge-stock_min', bg: '' }
          return (
            <div key={a.id} className={`card border ${cfg.bg} flex items-center gap-4`}>
              <AlertTriangle size={20} className="text-orange-400 flex-shrink-0" />
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1"><span className={cfg.class}>{cfg.label}</span><span className="text-white text-sm font-medium">{a.nom || a.uid_tag}</span></div>
                <p className="text-gray-400 text-sm">{a.message}</p>
                <p className="text-gray-600 text-xs mt-1">{new Date(a.timestamp).toLocaleString('fr-FR')}</p>
              </div>
              <div className="flex gap-2 flex-shrink-0">
                <button onClick={() => resoudre(a.id)} className="p-2 bg-green-600/20 hover:bg-green-600 rounded-xl text-green-400 hover:text-white transition-all"><CheckCircle size={16} /></button>
                <button onClick={() => supprimer(a.id)} className="p-2 bg-red-600/20 hover:bg-red-600 rounded-xl text-red-400 hover:text-white transition-all"><Trash2 size={16} /></button>
              </div>
            </div>
          )
        })}
      </div>

      {resolues.length > 0 && (
        <div className="space-y-2">
          <h3 className="text-gray-500 font-medium text-sm">Résolues ({resolues.length})</h3>
          {resolues.map(a => (
            <div key={a.id} className="flex items-center gap-3 p-3 bg-gray-800/20 rounded-xl opacity-60">
              <CheckCircle size={16} className="text-green-400 flex-shrink-0" />
              <p className="text-gray-500 text-sm flex-1">{a.message}</p>
              <button onClick={() => supprimer(a.id)} className="p-1 text-gray-600 hover:text-red-400 transition-colors"><Trash2 size={14} /></button>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
