import { NavLink } from 'react-router-dom'
import { LayoutDashboard, Package, AlertTriangle, History, MapPin, Bot, FlaskConical, Wifi, WifiOff } from 'lucide-react'

const navItems = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/articles', icon: Package, label: 'Articles' },
  { to: '/alertes', icon: AlertTriangle, label: 'Alertes' },
  { to: '/historique', icon: History, label: 'Historique' },
  { to: '/emplacements', icon: MapPin, label: 'Emplacements' },
  { to: '/assistant', icon: Bot, label: 'Assistant IA' },
  { to: '/simulation', icon: FlaskConical, label: 'Simulation', roles: ['admin'] },
]

export default function Sidebar({ connected, user, onLogout }) {
  return (
    <aside className="fixed left-0 top-0 h-screen w-64 bg-dark-850 border-r border-gray-800 flex flex-col z-50" style={{background:'#111827'}}>
      <div className="p-6 border-b border-gray-800">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-blue-600 rounded-xl flex items-center justify-center font-bold text-white text-lg">D</div>
          <div>
            <h1 className="font-bold text-white text-sm">DIVA Stock</h1>
            <p className="text-xs text-gray-500">Gestion RFID</p>
          </div>
        </div>
      </div>

      <nav className="flex-1 p-4 space-y-1">
        {navItems.filter(({ roles }) => !roles || roles.includes(user?.role)).map(({ to, icon: Icon, label }) => (
          <NavLink key={to} to={to} end={to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-medium transition-all duration-200 ${
                isActive ? 'bg-blue-600 text-white shadow-lg shadow-blue-900/30' : 'text-gray-400 hover:bg-gray-800 hover:text-white'
              }`
            }>
            <Icon size={18} />
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="p-4 border-t border-gray-800">
        <div className="px-4 pb-3">
          <p className="text-xs text-gray-500">Connecté en tant que</p>
          <p className="text-sm text-white font-medium truncate">{user?.username || 'utilisateur'}</p>
          <p className="text-xs text-blue-300 uppercase tracking-wide">{user?.role || ''}</p>
        </div>

        <button
          type="button"
          onClick={onLogout}
          className="w-full mb-3 px-4 py-2 rounded-lg text-sm font-medium text-gray-200 bg-gray-800 hover:bg-gray-700 transition-colors"
        >
          Se déconnecter
        </button>

        <div className={`flex items-center gap-2 px-4 py-3 rounded-xl text-xs font-medium ${connected ? 'bg-green-900/30 text-green-400' : 'bg-red-900/30 text-red-400'}`}>
          {connected ? <><Wifi size={14} /><span>WebSocket connecté</span><div className="w-2 h-2 bg-green-400 rounded-full ml-auto pulse-ring" /></> : <><WifiOff size={14} /><span>Déconnecté</span></>}
        </div>
      </div>
    </aside>
  )
}
