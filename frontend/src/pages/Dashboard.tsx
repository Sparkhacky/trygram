import { useQuery } from '@tanstack/react-query'
import { statsApi } from '../api/client'
import StatCard from '../components/StatCard'
import StatusBadge from '../components/StatusBadge'
import { formatDistanceToNow } from 'date-fns'
import { Activity } from 'lucide-react'

export default function Dashboard() {
  const { data, isLoading } = useQuery({
    queryKey: ['stats'],
    queryFn: statsApi.dashboard,
    refetchInterval: 30_000,
  })

  if (isLoading) {
    return (
      <div className="p-8">
        <div className="animate-pulse space-y-4">
          <div className="h-8 bg-slate-800 rounded w-1/4" />
          <div className="grid grid-cols-3 gap-4">
            {[...Array(6)].map((_, i) => (
              <div key={i} className="h-28 bg-slate-800 rounded-xl" />
            ))}
          </div>
        </div>
      </div>
    )
  }

  if (!data) return null

  return (
    <div className="p-8">
      <div className="mb-6">
        <h1 className="text-xl font-semibold">Dashboard</h1>
        <p className="text-sm text-slate-400 mt-0.5">Platform overview</p>
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-2 lg:grid-cols-3 gap-4 mb-8">
        <StatCard label="Total Channels" value={data.total_channels} />
        <StatCard label="Active Channels" value={data.active_channels} accent="green" />
        <StatCard label="Total Messages" value={data.total_messages} />
        <StatCard label="Tracked Users" value={data.total_users} />
        <StatCard label="IOCs Extracted" value={data.total_iocs} />
        <StatCard
          label="Malicious IOCs"
          value={data.malicious_iocs}
          accent={data.malicious_iocs > 0 ? 'red' : 'default'}
        />
      </div>

      {/* Recent jobs */}
      <div className="card">
        <div className="flex items-center gap-2 mb-4">
          <Activity size={16} className="text-brand-400" />
          <h2 className="font-medium text-sm">Recent Scrape Jobs</h2>
        </div>

        {data.recent_jobs.length === 0 ? (
          <p className="text-slate-500 text-sm">No jobs yet. Add a channel to get started.</p>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-xs text-slate-500 border-b border-slate-700/50">
                <th className="text-left py-2 font-medium">Channel</th>
                <th className="text-left py-2 font-medium">Status</th>
                <th className="text-left py-2 font-medium">Messages</th>
                <th className="text-left py-2 font-medium">IOCs</th>
                <th className="text-left py-2 font-medium">Started</th>
              </tr>
            </thead>
            <tbody>
              {data.recent_jobs.map(job => (
                <tr key={job.id} className="border-b border-slate-800 last:border-0">
                  <td className="py-2 text-slate-300">#{job.channel_id}</td>
                  <td className="py-2">
                    <StatusBadge status={job.status} />
                  </td>
                  <td className="py-2 text-slate-300">{job.messages_scraped}</td>
                  <td className="py-2 text-slate-300">{job.iocs_found}</td>
                  <td className="py-2 text-slate-500">
                    {formatDistanceToNow(new Date(job.started_at), { addSuffix: true })}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
