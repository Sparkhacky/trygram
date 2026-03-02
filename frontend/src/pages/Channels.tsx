import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { channelsApi } from '../api/client'
import PageHeader from '../components/PageHeader'
import StatusBadge from '../components/StatusBadge'
import EmptyState from '../components/EmptyState'
import { formatDistanceToNow } from 'date-fns'
import { Plus, RefreshCw, Trash2, Radio } from 'lucide-react'

export default function Channels() {
  const qc = useQueryClient()
  const [showAdd, setShowAdd] = useState(false)
  const [identifier, setIdentifier] = useState('')
  const [interval, setInterval] = useState(60)

  const { data: channels = [], isLoading } = useQuery({
    queryKey: ['channels'],
    queryFn: () => channelsApi.list(),
    refetchInterval: 15_000,
  })

  const addMutation = useMutation({
    mutationFn: () => channelsApi.add(identifier, interval),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['channels'] })
      setShowAdd(false)
      setIdentifier('')
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => channelsApi.delete(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['channels'] }),
  })

  const scrapeMutation = useMutation({
    mutationFn: (id: number) => channelsApi.scrape(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['channels'] }),
  })

  return (
    <div className="p-8">
      <PageHeader
        title="Channels"
        description="Telegram channels and groups under monitoring"
        action={
          <button
            onClick={() => setShowAdd(true)}
            className="flex items-center gap-2 px-3 py-2 bg-brand-600 hover:bg-brand-700 text-white text-sm rounded-lg transition-colors"
          >
            <Plus size={14} />
            Add Channel
          </button>
        }
      />

      {/* Add channel modal */}
      {showAdd && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50">
          <div className="bg-surface-800 border border-slate-700 rounded-xl p-6 w-full max-w-md">
            <h2 className="font-semibold mb-4">Add Channel</h2>
            <div className="space-y-3">
              <div>
                <label className="text-xs text-slate-400 mb-1 block">Username or t.me link</label>
                <input
                  className="w-full bg-surface-900 border border-slate-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
                  placeholder="@channelname or t.me/channelname"
                  value={identifier}
                  onChange={e => setIdentifier(e.target.value)}
                />
              </div>
              <div>
                <label className="text-xs text-slate-400 mb-1 block">
                  Scrape interval (minutes)
                </label>
                <input
                  type="number"
                  min={5}
                  max={10080}
                  className="w-full bg-surface-900 border border-slate-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
                  value={interval}
                  onChange={e => setInterval(Number(e.target.value))}
                />
              </div>
            </div>
            {addMutation.error && (
              <p className="text-red-400 text-xs mt-2">
                {(addMutation.error as Error).message}
              </p>
            )}
            <div className="flex gap-2 mt-5 justify-end">
              <button
                onClick={() => setShowAdd(false)}
                className="px-4 py-2 text-sm text-slate-400 hover:text-slate-200"
              >
                Cancel
              </button>
              <button
                onClick={() => addMutation.mutate()}
                disabled={!identifier || addMutation.isPending}
                className="px-4 py-2 text-sm bg-brand-600 hover:bg-brand-700 text-white rounded-lg disabled:opacity-50"
              >
                {addMutation.isPending ? 'Adding…' : 'Add & Scrape'}
              </button>
            </div>
          </div>
        </div>
      )}

      {isLoading ? (
        <div className="space-y-2">
          {[...Array(3)].map((_, i) => (
            <div key={i} className="h-16 bg-slate-800 rounded-xl animate-pulse" />
          ))}
        </div>
      ) : channels.length === 0 ? (
        <EmptyState
          title="No channels yet"
          description="Add a Telegram channel to start monitoring it."
          action={
            <button
              onClick={() => setShowAdd(true)}
              className="flex items-center gap-2 px-3 py-2 bg-brand-600 text-white text-sm rounded-lg"
            >
              <Plus size={14} /> Add Channel
            </button>
          }
        />
      ) : (
        <div className="space-y-2">
          {channels.map(ch => (
            <div key={ch.id} className="card flex items-center gap-4">
              <div className="w-10 h-10 rounded-full bg-brand-600/20 flex items-center justify-center flex-shrink-0">
                <Radio size={18} className="text-brand-400" />
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span className="font-medium text-sm truncate">{ch.title}</span>
                  {ch.is_scam && <span className="badge-red">SCAM</span>}
                  {ch.is_verified && <span className="badge-green">Verified</span>}
                </div>
                <div className="flex items-center gap-3 mt-0.5">
                  {ch.username && (
                    <span className="text-xs text-slate-500">@{ch.username}</span>
                  )}
                  <span className="text-xs text-slate-500">{ch.channel_type}</span>
                  {ch.member_count && (
                    <span className="text-xs text-slate-500">
                      {ch.member_count.toLocaleString()} members
                    </span>
                  )}
                </div>
              </div>
              <div className="flex items-center gap-4 flex-shrink-0">
                <StatusBadge status={ch.scrape_status} />
                <span className="text-xs text-slate-500">
                  {ch.last_scraped_at
                    ? formatDistanceToNow(new Date(ch.last_scraped_at), { addSuffix: true })
                    : 'Never'}
                </span>
                <div className="flex items-center gap-1">
                  <button
                    onClick={() => scrapeMutation.mutate(ch.id)}
                    className="p-1.5 text-slate-400 hover:text-brand-400 rounded transition-colors"
                    title="Trigger scrape"
                  >
                    <RefreshCw size={14} />
                  </button>
                  <button
                    onClick={() => {
                      if (confirm(`Delete ${ch.title}?`)) deleteMutation.mutate(ch.id)
                    }}
                    className="p-1.5 text-slate-400 hover:text-red-400 rounded transition-colors"
                    title="Delete channel"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
