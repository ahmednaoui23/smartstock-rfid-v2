import { useState, useCallback, useEffect } from 'react'
import { Package, AlertTriangle, TrendingDown, Activity, ArrowDownCircle, ArrowUpCircle } from 'lucide-react'
import KPICard from '../components/dashboard/KPICard'
import LiveFeed from '../components/dashboard/LiveFeed'
import StatsChart from '../components/dashboard/StatsChart'
import { dashboardAPI, mouvementsAPI, alertesAPI } from '../services/api'
import useWebSocket from '../hooks/useWebSocket'
import usePolling from '../hooks/usePolling'

export default function Dashboard() {
  const [kpis, setKpis] = useState(null)
  const [stats, setStats] = useState([])
  const [alertes, setAlertes] = useState([])
  const [liveScans, setLiveScans] = useState([])

  const onMessage = useCallback((msg) => {
    if (msg.type === 'scan') {
      setLiveScans(prev => [msg, ...prev].slice(0, 20))
    }
  }, [])

  const { connected } = useWebSocket(onMessage)

  const fetchData = useCallback(async () => {
    try {
      const [k, s, a] = await Promise.all([
        dashboardAPI.getKPIs(),
        mouvementsAPI.getStatsJour(7),
        alertesAPI.getActives(),
      ])
      setKpis(k.data)
      setStats(s.data)
      setAlertes(a.data.slice(0, 5))
    } catch (e) { console.error(e) }
  }, [])

  usePolling(fetchData, 10000)

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Dashboard</h1>
        <p className="text-gray-400 text-sm mt-1">Usine DIVA — Gestion de stock RFID en temps réel</p>
      </div>

      <div className="grid grid-cols-2 xl:grid-cols-4 gap-4">
        <KPICard title="Total articles" value={kpis?.total_articles} icon={Package} color="blue" />
        <KPICard title="Alertes actives" value={kpis?.alertes_actives} icon={AlertTriangle} color="red" />
        <KPICard title="Articles critiques" value={kpis?.articles_critiques} icon={TrendingDown} color="orange" />
        <KPICard title="Mouvements aujourd'hui" value={kpis?.mouvements_aujourd_hui} icon={Activity} color="green"
          sub={`↓ ${kpis?.entrees_aujourd_hui || 0} entrées  ↑ ${kpis?.sorties_aujourd_hui || 0} sorties`} />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <StatsChart data={stats} />
        <LiveFeed scans={liveScans} />
      </div>

      {alertes.length > 0 && (
        <div className="card">
          <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
            <AlertTriangle size={18} className="text-red-400" /> Alertes récentes
          </h3>
          <div className="space-y-2">
            {alertes.map(a => (
              <div key={a.id} className="flex items-center gap-3 p-3 bg-gray-800/40 rounded-xl">
                <span className={`badge-${a.type_alerte}`}>{a.type_alerte}</span>
                <p className="text-gray-300 text-sm flex-1">{a.message}</p>
                <p className="text-gray-600 text-xs">{new Date(a.timestamp).toLocaleString('fr-FR')}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
