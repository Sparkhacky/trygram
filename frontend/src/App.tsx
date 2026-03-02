import { Routes, Route, NavLink, useLocation } from 'react-router-dom'
import {
  LayoutDashboard,
  Radio,
  MessageSquare,
  Users,
  ShieldAlert,
  Bell,
  Search,
} from 'lucide-react'
import Dashboard from './pages/Dashboard'
import Channels from './pages/Channels'
import Messages from './pages/Messages'
import UsersPage from './pages/UsersPage'
import IOCsPage from './pages/IOCsPage'
import AlertsPage from './pages/AlertsPage'
import SearchPage from './pages/SearchPage'

const NAV_ITEMS = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/channels', icon: Radio, label: 'Channels' },
  { to: '/messages', icon: MessageSquare, label: 'Messages' },
  { to: '/users', icon: Users, label: 'Users' },
  { to: '/iocs', icon: ShieldAlert, label: 'IOCs' },
  { to: '/alerts', icon: Bell, label: 'Alerts' },
  { to: '/search', icon: Search, label: 'Search' },
]

export default function App() {
  return (
    <div className="flex h-screen overflow-hidden">
      {/* Sidebar */}
      <aside className="w-56 flex-shrink-0 bg-surface-900 border-r border-slate-700/50 flex flex-col">
        {/* Logo */}
        <div className="px-4 py-5 border-b border-slate-700/50">
          <span className="text-brand-500 font-bold text-lg tracking-tight">TG-OSINT</span>
          <p className="text-slate-500 text-xs mt-0.5">Telegram Intelligence</p>
        </div>

        {/* Nav */}
        <nav className="flex-1 px-2 py-4 space-y-0.5 overflow-y-auto">
          {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors ${
                  isActive
                    ? 'bg-brand-600/20 text-brand-400 font-medium'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-700/40'
                }`
              }
            >
              <Icon size={16} />
              {label}
            </NavLink>
          ))}
        </nav>

        {/* Footer */}
        <div className="px-4 py-3 border-t border-slate-700/50">
          <p className="text-xs text-slate-600">v0.1.0 · MIT License</p>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-y-auto">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/channels" element={<Channels />} />
          <Route path="/messages" element={<Messages />} />
          <Route path="/users" element={<UsersPage />} />
          <Route path="/iocs" element={<IOCsPage />} />
          <Route path="/alerts" element={<AlertsPage />} />
          <Route path="/search" element={<SearchPage />} />
        </Routes>
      </main>
    </div>
  )
}
