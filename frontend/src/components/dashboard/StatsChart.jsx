import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'

export default function StatsChart({ data }) {
  const grouped = {}
  if (data) {
    data.forEach(({ jour, type_mouvement, total }) => {
      const key = new Date(jour).toLocaleDateString('fr-FR', { weekday: 'short', day: 'numeric' })
      if (!grouped[key]) grouped[key] = { jour: key, ENTREE: 0, SORTIE: 0 }
      grouped[key][type_mouvement] = parseInt(total)
    })
  }
  const chartData = Object.values(grouped).reverse()

  return (
    <div className="card">
      <h3 className="text-white font-semibold mb-4">Mouvements — 7 derniers jours</h3>
      <ResponsiveContainer width="100%" height={220}>
        <BarChart data={chartData} margin={{ top: 5, right: 10, left: -20, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#2d3748" />
          <XAxis dataKey="jour" tick={{ fill: '#9ca3af', fontSize: 11 }} />
          <YAxis tick={{ fill: '#9ca3af', fontSize: 11 }} />
          <Tooltip contentStyle={{ background: '#1e2433', border: '1px solid #374151', borderRadius: 8, color: '#fff' }} />
          <Legend wrapperStyle={{ color: '#9ca3af', fontSize: 12 }} />
          <Bar dataKey="ENTREE" fill="#22c55e" radius={[4, 4, 0, 0]} />
          <Bar dataKey="SORTIE" fill="#ef4444" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
