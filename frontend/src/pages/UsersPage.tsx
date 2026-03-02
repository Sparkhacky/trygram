import { useQuery } from '@tanstack/react-query'
import { usersApi } from '../api/client'
import PageHeader from '../components/PageHeader'
import EmptyState from '../components/EmptyState'
import { formatDistanceToNow } from 'date-fns'
import { Bot, ShieldCheck, AlertTriangle } from 'lucide-react'

export default function UsersPage() {
  const { data: users = [], isLoading } = useQuery({
    queryKey: ['users'],
    queryFn: () => usersApi.list(0, 100),
  })

  const displayName = (u: (typeof users)[0]) =>
    [u.first_name, u.last_name].filter(Boolean).join(' ') || u.username || `#${u.telegram_id}`

  return (
    <div className="p-8">
      <PageHeader
        title="Users"
        description={`${users.length} users observed across all monitored channels`}
      />

      {isLoading ? (
        <div className="space-y-2">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="h-14 bg-slate-800 rounded-xl animate-pulse" />
          ))}
        </div>
      ) : users.length === 0 ? (
        <EmptyState
          title="No users yet"
          description="Users are collected when scraping group member lists."
        />
      ) : (
        <div className="card overflow-hidden p-0">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-xs text-slate-500 border-b border-slate-700/50">
                <th className="text-left px-4 py-3 font-medium">User</th>
                <th className="text-left px-4 py-3 font-medium">Telegram ID</th>
                <th className="text-left px-4 py-3 font-medium">Flags</th>
                <th className="text-left px-4 py-3 font-medium">Risk Score</th>
                <th className="text-left px-4 py-3 font-medium">Breaches</th>
                <th className="text-left px-4 py-3 font-medium">Last Seen</th>
              </tr>
            </thead>
            <tbody>
              {users.map(u => (
                <tr key={u.id} className="border-b border-slate-800 last:border-0 hover:bg-slate-800/30">
                  <td className="px-4 py-3">
                    <div>
                      <p className="font-medium text-slate-200">{displayName(u)}</p>
                      {u.username && <p className="text-xs text-slate-500">@{u.username}</p>}
                    </div>
                  </td>
                  <td className="px-4 py-3 text-slate-400 font-mono text-xs">{u.telegram_id}</td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-1.5">
                      {u.is_bot && <span className="flex items-center gap-1 badge-blue"><Bot size={10} />Bot</span>}
                      {u.is_verified && <span className="flex items-center gap-1 badge-green"><ShieldCheck size={10} />Verified</span>}
                      {u.is_scam && <span className="flex items-center gap-1 badge-red"><AlertTriangle size={10} />Scam</span>}
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <span className={u.risk_score > 5 ? 'text-red-400 font-medium' : 'text-slate-400'}>
                      {u.risk_score.toFixed(1)}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    {u.breach_count > 0 ? (
                      <span className="badge-red">{u.breach_count}</span>
                    ) : (
                      <span className="text-slate-600">—</span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-slate-500 text-xs">
                    {formatDistanceToNow(new Date(u.last_seen_at), { addSuffix: true })}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
