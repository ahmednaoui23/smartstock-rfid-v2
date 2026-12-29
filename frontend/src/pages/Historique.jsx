import { useState, useCallback } from 'react'
import { ArrowDownCircle, ArrowUpCircle, Filter } from 'lucide-react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'
import { mouvementsAPI } from '../services/api'
import usePolling from '../hooks/usePolling'

export default function Historique() {
  const [mouvements, setMouvements] = useState([])
  const [stats, setStats] = useState([])
  const [limit, setLimit] = useState(50)

  const fetch = useCallback(async () => {
    try {
      const [m, s] = await Promise.all([mouvementsAPI.getAll(null, limit), mouvementsAPI.getStatsJour(14)])
      setMouvements(m.data)
      setStats(s.data)
    } catch (e) { console.error(e) }
  }, [limit])

  usePolling(fetch, 10000)

  const grouped = {}
  stats.forEach(({ jour, type_mouvement, total }) => {
    const key = new Date(jour).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' })
    if (!grouped[key]) grouped[key] = { jour: key, ENTREE: 0, SORTIE: 0 }
    grouped[key][type_mouvement] = parseInt(total)
  })
  const chartData = Object.values(grouped).reverse()

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Historique</h1>
        <p className="text-gray-400 text-sm mt-1">{mouvements.length} mouvements affichés</p>
      </div>

      <div className="card">
        <h3 className="text-white font-semibold mb-4">Tendance — 14 derniers jours</h3>
        <ResponsiveContainer width="100%" height={200}>
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2d3748" />
            <XAxis dataKey="jour" tick={{ fill: '#9ca3af', fontSize: 11 }} />
            <YAxis tick={{ fill: '#9ca3af', fontSize: 11 }} />
            <Tooltip contentStyle={{ background: '#1e2433', border: '1px solid #374151', borderRadius: 8, color: '#fff' }} />
            <Legend wrapperStyle={{ color: '#9ca3af', fontSize: 12 }} />
            <Line type="monotone" dataKey="ENTREE" stroke="#22c55e" strokeWidth={2} dot={false} />
            <Line type="monotone" dataKey="SORTIE" stroke="#ef4444" strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-white font-semibold">Tous les mouvements</h3>
          <div className="flex items-center gap-2">
            <Filter size={14} className="text-gray-500" />
            <select value={limit} onChange={e => setLimit(+e.target.value)}
              className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none">
              <option value={25}>25 derniers</option>
              <option value={50}>50 derniers</option>
              <option value={100}>100 derniers</option>
            </select>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-400 text-left border-b border-gray-700">
                <th className="pb-3 pr-4">Type</th>
                <th className="pb-3 pr-4">Article</th>
                <th className="pb-3 pr-4">UID Tag</th>
                <th className="pb-3 pr-4">Quantité</th>
                <th className="pb-3 pr-4">Emplacement</th>
                <th className="pb-3 pr-4">Opérateur</th>
                <th className="pb-3">Horodatage</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-800/50">
              {mouvements.map(m => (
                <tr key={m.id} className="hover:bg-gray-800/20 transition-colors">
                  <td className="py-3 pr-4">
                    <div className="flex items-center gap-2">
                      {m.type_mouvement === 'ENTREE' ? <ArrowDownCircle size={16} className="text-green-400" /> : <ArrowUpCircle size={16} className="text-red-400" />}
                      <span className={m.type_mouvement === 'ENTREE' ? 'badge-entree' : 'badge-sortie'}>{m.type_mouvement}</span>
                    </div>
                  </td>
                  <td className="py-3 pr-4 text-white">{m.nom || '—'}</td>
                  <td className="py-3 pr-4"><span className="font-mono text-blue-400 text-xs">{m.uid_tag}</span></td>
                  <td className="py-3 pr-4 text-gray-300">{m.quantite}</td>
                  <td className="py-3 pr-4 text-gray-400 text-xs">{m.emplacement}</td>
                  <td className="py-3 pr-4 text-gray-500 text-xs">{m.operateur}</td>
                  <td className="py-3 text-gray-500 text-xs">{new Date(m.timestamp).toLocaleString('fr-FR')}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {mouvements.length === 0 && <p className="text-center text-gray-500 py-12">Aucun mouvement enregistré</p>}
        </div>
      </div>
    </div>
  )
}
