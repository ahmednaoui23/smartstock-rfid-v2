import { ArrowDownCircle, ArrowUpCircle } from 'lucide-react'

export default function LiveFeed({ scans }) {
  return (
    <div className="card h-80 overflow-hidden">
      <h3 className="text-white font-semibold mb-4 flex items-center gap-2">
        <span className="w-2 h-2 bg-green-400 rounded-full pulse-ring inline-block" />
        Scans en temps réel
      </h3>
      <div className="space-y-2 overflow-y-auto h-60">
        {scans.length === 0 && <p className="text-gray-500 text-sm text-center mt-8">En attente de scans...</p>}
        {scans.map((scan, i) => (
          <div key={i} className="flex items-center gap-3 p-3 bg-gray-800/50 rounded-xl animate-fade-in">
            {scan.data?.type_mouvement === 'ENTREE'
              ? <ArrowDownCircle size={18} className="text-green-400 flex-shrink-0" />
              : <ArrowUpCircle size={18} className="text-red-400 flex-shrink-0" />}
            <div className="flex-1 min-w-0">
              <p className="text-white text-sm font-medium truncate">{scan.data?.nom || scan.data?.uid_tag}</p>
              <p className="text-gray-500 text-xs font-mono">{scan.data?.uid_tag}</p>
            </div>
            <div className="text-right flex-shrink-0">
              <span className={scan.data?.type_mouvement === 'ENTREE' ? 'badge-entree' : 'badge-sortie'}>
                {scan.data?.type_mouvement}
              </span>
              <p className="text-gray-600 text-xs mt-1">{new Date(scan.data?.timestamp).toLocaleTimeString('fr-FR')}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
