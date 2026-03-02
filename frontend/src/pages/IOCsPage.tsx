import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { iocsApi } from '../api/client'
import PageHeader from '../components/PageHeader'
import EmptyState from '../components/EmptyState'
import { formatDistanceToNow } from 'date-fns'
import { Zap, ExternalLink } from 'lucide-react'

const IOC_TYPES = ['domain', 'ip', 'url', 'hash_md5', 'hash_sha1', 'hash_sha256', 'email', 'bitcoin']

export default function IOCsPage() {
  const qc = useQueryClient()
  const [typeFilter, setTypeFilter] = useState<string>('')
  const [maliciousOnly, setMaliciousOnly] = useState(false)

  const { data: iocs = [], isLoading } = useQuery({
    queryKey: ['iocs', typeFilter, maliciousOnly],
    queryFn: () =>
      iocsApi.list({
        ioc_type: typeFilter || undefined,
        is_malicious: maliciousOnly ? true : undefined,
        limit: 200,
      }),
    refetchInterval: 30_000,
  })

  const enrichMutation = useMutation({
    mutationFn: (id: number) => iocsApi.enrich(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['iocs'] }),
  })

  const enrichAllMutation = useMutation({
    mutationFn: iocsApi.enrichAll,
  })

  return (
    <div className="p-8">
      <PageHeader
        title="IOCs"
        description="Indicators of Compromise extracted from messages"
        action={
          <button
            onClick={() => enrichAllMutation.mutate()}
            disabled={enrichAllMutation.isPending}
            className="flex items-center gap-2 px-3 py-2 bg-amber-600/20 hover:bg-amber-600/30 text-amber-400 text-sm rounded-lg transition-colors"
          >
            <Zap size={14} />
            {enrichAllMutation.isPending ? 'Queued…' : 'Enrich All (VT)'}
          </button>
        }
      />

      {/* Filters */}
      <div className="flex items-center gap-3 mb-4">
        <select
          className="bg-surface-800 border border-slate-700 text-sm rounded-lg px-3 py-2 focus:outline-none"
          value={typeFilter}
          onChange={e => setTypeFilter(e.target.value)}
        >
          <option value="">All types</option>
          {IOC_TYPES.map(t => (
            <option key={t} value={t}>{t}</option>
          ))}
        </select>
        <label className="flex items-center gap-2 text-sm text-slate-400 cursor-pointer">
          <input
            type="checkbox"
            checked={maliciousOnly}
            onChange={e => setMaliciousOnly(e.target.checked)}
            className="rounded"
          />
          Malicious only
        </label>
      </div>

      {isLoading ? (
        <div className="space-y-2">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="h-12 bg-slate-800 rounded-xl animate-pulse" />
          ))}
        </div>
      ) : iocs.length === 0 ? (
        <EmptyState title="No IOCs found" description="IOCs are extracted automatically from message content." />
      ) : (
        <div className="card overflow-hidden p-0">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-xs text-slate-500 border-b border-slate-700/50">
                <th className="text-left px-4 py-3 font-medium">Type</th>
                <th className="text-left px-4 py-3 font-medium">Value</th>
                <th className="text-left px-4 py-3 font-medium">VT Score</th>
                <th className="text-left px-4 py-3 font-medium">Threat</th>
                <th className="text-left px-4 py-3 font-medium">First Seen</th>
                <th className="text-left px-4 py-3 font-medium">Actions</th>
              </tr>
            </thead>
            <tbody>
              {iocs.map(ioc => (
                <tr key={ioc.id} className="border-b border-slate-800 last:border-0 hover:bg-slate-800/30">
                  <td className="px-4 py-2.5">
                    <span className="badge-blue font-mono">{ioc.ioc_type}</span>
                  </td>
                  <td className="px-4 py-2.5 font-mono text-xs text-slate-300 max-w-xs truncate">
                    {ioc.value}
                  </td>
                  <td className="px-4 py-2.5">
                    {ioc.vt_score ? (
                      <span className={ioc.is_malicious ? 'text-red-400 font-medium' : 'text-emerald-400'}>
                        {ioc.vt_score}
                      </span>
                    ) : (
                      <span className="text-slate-600">—</span>
                    )}
                  </td>
                  <td className="px-4 py-2.5 text-xs text-slate-400">
                    {ioc.threat_names?.length ? ioc.threat_names.join(', ') : '—'}
                  </td>
                  <td className="px-4 py-2.5 text-xs text-slate-500">
                    {formatDistanceToNow(new Date(ioc.first_seen_at), { addSuffix: true })}
                  </td>
                  <td className="px-4 py-2.5">
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => enrichMutation.mutate(ioc.id)}
                        disabled={enrichMutation.isPending}
                        className="text-xs text-amber-400 hover:text-amber-300 flex items-center gap-1"
                      >
                        <Zap size={10} /> Enrich
                      </button>
                      {ioc.vt_score && (
                        <a
                          href={`https://www.virustotal.com/gui/search/${ioc.value}`}
                          target="_blank"
                          rel="noreferrer"
                          className="text-xs text-blue-400 hover:text-blue-300 flex items-center gap-1"
                        >
                          <ExternalLink size={10} /> VT
                        </a>
                      )}
                    </div>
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
