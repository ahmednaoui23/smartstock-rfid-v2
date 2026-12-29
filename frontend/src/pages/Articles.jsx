import { useState, useEffect, useCallback } from 'react'
import { Search, Edit2, Check, X, AlertTriangle } from 'lucide-react'
import { articlesAPI } from '../services/api'
import usePolling from '../hooks/usePolling'

function ProgressBar({ value, max, seuil }) {
  const pct = Math.min(100, (value / (max || 1)) * 100)
  const color = value === 0 ? 'bg-red-500' : value <= seuil ? 'bg-orange-400' : 'bg-green-500'
  return (
    <div className="w-full bg-gray-700 rounded-full h-2">
      <div className={`h-2 rounded-full transition-all duration-500 ${color}`} style={{ width: `${pct}%` }} />
    </div>
  )
}

export default function Articles() {
  const [articles, setArticles] = useState([])
  const [search, setSearch] = useState('')
  const [editId, setEditId] = useState(null)
  const [editData, setEditData] = useState({})

  const fetch = useCallback(async () => {
    try {
      const { data } = await articlesAPI.getAll()
      setArticles(data)
    } catch (e) { console.error(e) }
  }, [])

  usePolling(fetch, 8000)

  const filtered = articles.filter(a =>
    a.nom?.toLowerCase().includes(search.toLowerCase()) ||
    a.uid_tag?.toLowerCase().includes(search.toLowerCase())
  )

  const startEdit = (a) => { setEditId(a.uid_tag); setEditData({ nom: a.nom, seuil_min: a.seuil_min }) }
  const cancelEdit = () => { setEditId(null); setEditData({}) }
  const saveEdit = async (uid) => {
    try { await articlesAPI.update(uid, editData); cancelEdit(); fetch() } catch (e) { console.error(e) }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Articles</h1>
          <p className="text-gray-400 text-sm mt-1">{articles.length} articles en base</p>
        </div>
        <div className="relative">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
          <input value={search} onChange={e => setSearch(e.target.value)} placeholder="Rechercher..."
            className="pl-9 pr-4 py-2 bg-gray-800 border border-gray-700 rounded-xl text-sm text-white placeholder-gray-500 focus:outline-none focus:border-blue-500 w-64" />
        </div>
      </div>

      <div className="card overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-gray-400 text-left border-b border-gray-700">
              <th className="pb-3 pr-4">Article</th>
              <th className="pb-3 pr-4">UID Tag</th>
              <th className="pb-3 pr-4">Statut</th>
              <th className="pb-3 pr-4">Stock</th>
              <th className="pb-3 pr-4">Emplacement</th>
              <th className="pb-3">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-800">
            {filtered.map(a => (
              <tr key={a.uid_tag} className="hover:bg-gray-800/30 transition-colors">
                <td className="py-4 pr-4">
                  {editId === a.uid_tag ? (
                    <input value={editData.nom} onChange={e => setEditData(p => ({ ...p, nom: e.target.value }))}
                      className="bg-gray-700 border border-blue-500 rounded-lg px-3 py-1 text-white text-sm w-full focus:outline-none" />
                  ) : (
                    <div>
                      <p className="text-white font-medium">{a.nom}</p>
                      <p className="text-gray-500 text-xs">{a.type}</p>
                    </div>
                  )}
                </td>
                <td className="py-4 pr-4"><span className="font-mono text-blue-400 text-xs bg-blue-900/20 px-2 py-1 rounded">{a.uid_tag}</span></td>
                <td className="py-4 pr-4">
                  <span className={`text-xs font-medium px-2 py-1 rounded-full ${a.statut === 'en_stock' ? 'bg-green-900/40 text-green-400' : 'bg-red-900/40 text-red-400'}`}>
                    {a.statut === 'en_stock' ? 'En stock' : 'Hors stock'}
                  </span>
                </td>
                <td className="py-4 pr-4 w-40">
                  <div className="space-y-1">
                    <div className="flex justify-between text-xs">
                      <span className="text-white font-medium">{a.quantite_actuelle}</span>
                      {editId === a.uid_tag ? (
                        <input type="number" value={editData.seuil_min} onChange={e => setEditData(p => ({ ...p, seuil_min: +e.target.value }))}
                          className="bg-gray-700 border border-blue-500 rounded px-1 py-0 text-white text-xs w-16 text-right focus:outline-none" />
                      ) : (
                        <span className="text-gray-500">seuil: {a.seuil_min}</span>
                      )}
                    </div>
                    <ProgressBar value={a.quantite_actuelle} max={a.quantite_actuelle + a.seuil_min * 2} seuil={a.seuil_min} />
                    {a.quantite_actuelle <= a.seuil_min && a.quantite_actuelle > 0 && (
                      <p className="text-orange-400 text-xs flex items-center gap-1"><AlertTriangle size={10} /> Stock bas</p>
                    )}
                  </div>
                </td>
                <td className="py-4 pr-4"><span className="text-gray-400 text-xs">{a.emplacement_actuel}</span></td>
                <td className="py-4">
                  {editId === a.uid_tag ? (
                    <div className="flex gap-2">
                      <button onClick={() => saveEdit(a.uid_tag)} className="p-1.5 bg-green-600 rounded-lg hover:bg-green-500 transition-colors"><Check size={14} /></button>
                      <button onClick={cancelEdit} className="p-1.5 bg-gray-700 rounded-lg hover:bg-gray-600 transition-colors"><X size={14} /></button>
                    </div>
                  ) : (
                    <button onClick={() => startEdit(a)} className="p-1.5 bg-gray-700 rounded-lg hover:bg-blue-600 transition-colors text-gray-400 hover:text-white"><Edit2 size={14} /></button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {filtered.length === 0 && <p className="text-center text-gray-500 py-12">Aucun article trouvé</p>}
      </div>
    </div>
  )
}
