import { useState, useCallback } from 'react'
import { MapPin, Package } from 'lucide-react'
import { emplacementsAPI } from '../services/api'
import usePolling from '../hooks/usePolling'

const ZONE_COLORS = {
  'Zone reception': 'border-blue-500/40 bg-blue-500/5',
  'Zone production': 'border-green-500/40 bg-green-500/5',
  'Zone expedition': 'border-orange-500/40 bg-orange-500/5',
}

export default function Emplacements() {
  const [zones, setZones] = useState([])
  const [selected, setSelected] = useState(null)
  const [articles, setArticles] = useState([])

  const fetch = useCallback(async () => {
    try { const { data } = await emplacementsAPI.getZones(); setZones(data) } catch (e) { console.error(e) }
  }, [])

  usePolling(fetch, 10000)

  const selectZone = async (zone) => {
    setSelected(zone)
    try { const { data } = await emplacementsAPI.getArticlesZone(zone); setArticles(data) } catch (e) { console.error(e) }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Emplacements</h1>
        <p className="text-gray-400 text-sm mt-1">Localisation temps réel des articles par zone</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {zones.map(z => (
          <button key={z.zone} onClick={() => selectZone(z.zone)}
            className={`card border-2 text-left transition-all hover:scale-105 ${ZONE_COLORS[z.zone] || 'border-gray-700'} ${selected === z.zone ? 'ring-2 ring-blue-500' : ''}`}>
            <div className="flex items-center gap-3 mb-3">
              <MapPin size={20} className="text-blue-400" />
              <h3 className="text-white font-semibold">{z.zone}</h3>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div className="bg-gray-800/50 rounded-xl p-3 text-center">
                <p className="text-2xl font-bold text-white">{z.nb_articles}</p>
                <p className="text-gray-400 text-xs">Articles</p>
              </div>
              <div className="bg-gray-800/50 rounded-xl p-3 text-center">
                <p className="text-2xl font-bold text-white">{z.quantite_totale || 0}</p>
                <p className="text-gray-400 text-xs">Unités totales</p>
              </div>
            </div>
          </button>
        ))}
      </div>

      {selected && (
        <div className="card">
          <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
            <Package size={18} className="text-blue-400" /> Articles — {selected}
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
            {articles.map(a => (
              <div key={a.uid_tag} className="bg-gray-800/40 rounded-xl p-4">
                <div className="flex items-start justify-between">
                  <div>
                    <p className="text-white font-medium text-sm">{a.nom}</p>
                    <p className="font-mono text-blue-400 text-xs mt-0.5">{a.uid_tag}</p>
                  </div>
                  <span className={`text-xs px-2 py-0.5 rounded-full ${a.statut === 'en_stock' ? 'bg-green-900/40 text-green-400' : 'bg-red-900/40 text-red-400'}`}>
                    {a.statut === 'en_stock' ? 'En stock' : 'Hors stock'}
                  </span>
                </div>
                <div className="mt-3 flex items-center justify-between">
                  <span className="text-gray-400 text-xs">Quantité</span>
                  <span className={`font-bold text-lg ${a.quantite_actuelle === 0 ? 'text-red-400' : a.quantite_actuelle <= a.seuil_min ? 'text-orange-400' : 'text-white'}`}>
                    {a.quantite_actuelle}
                  </span>
                </div>
              </div>
            ))}
            {articles.length === 0 && <p className="text-gray-500 text-sm col-span-3 text-center py-8">Aucun article dans cette zone</p>}
          </div>
        </div>
      )}
    </div>
  )
}
