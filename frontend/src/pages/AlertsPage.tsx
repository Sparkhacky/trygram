import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { alertsApi, channelsApi } from '../api/client'
import PageHeader from '../components/PageHeader'
import EmptyState from '../components/EmptyState'
import { formatDistanceToNow } from 'date-fns'
import { Plus, Trash2, ToggleLeft, ToggleRight } from 'lucide-react'

export default function AlertsPage() {
  const qc = useQueryClient()
  const [showAdd, setShowAdd] = useState(false)
  const [form, setForm] = useState({
    channel_id: 0,
    name: '',
    keywords: '',
    regex_pattern: '',
    notify_webhook: '',
  })

  const { data: alerts = [], isLoading } = useQuery({
    queryKey: ['alerts'],
    queryFn: alertsApi.list,
  })

  const { data: channels = [] } = useQuery({
    queryKey: ['channels'],
    queryFn: () => channelsApi.list(),
  })

  const createMutation = useMutation({
    mutationFn: () =>
      alertsApi.create({
        channel_id: form.channel_id,
        name: form.name,
        keywords: form.keywords.split(',').map(k => k.trim()).filter(Boolean),
        regex_pattern: form.regex_pattern || undefined,
        notify_webhook: form.notify_webhook || undefined,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['alerts'] })
      setShowAdd(false)
      setForm({ channel_id: 0, name: '', keywords: '', regex_pattern: '', notify_webhook: '' })
    },
  })

  const deleteMutation = useMutation({
    mutationFn: alertsApi.delete,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['alerts'] }),
  })

  const toggleMutation = useMutation({
    mutationFn: alertsApi.toggle,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['alerts'] }),
  })

  const channelName = (id: number) => channels.find(c => c.id === id)?.title ?? `#${id}`

  return (
    <div className="p-8">
      <PageHeader
        title="Alerts"
        description="Keyword and pattern alerts for monitored channels"
        action={
          <button
            onClick={() => setShowAdd(true)}
            className="flex items-center gap-2 px-3 py-2 bg-brand-600 hover:bg-brand-700 text-white text-sm rounded-lg"
          >
            <Plus size={14} /> New Alert
          </button>
        }
      />

      {showAdd && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50">
          <div className="bg-surface-800 border border-slate-700 rounded-xl p-6 w-full max-w-md">
            <h2 className="font-semibold mb-4">New Alert</h2>
            <div className="space-y-3">
              <div>
                <label className="text-xs text-slate-400 mb-1 block">Channel</label>
                <select
                  className="w-full bg-surface-900 border border-slate-700 rounded-lg px-3 py-2 text-sm focus:outline-none"
                  value={form.channel_id}
                  onChange={e => setForm(f => ({ ...f, channel_id: Number(e.target.value) }))}
                >
                  <option value={0}>Select channel…</option>
                  {channels.map(c => (
                    <option key={c.id} value={c.id}>{c.title}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="text-xs text-slate-400 mb-1 block">Alert name</label>
                <input
                  className="w-full bg-surface-900 border border-slate-700 rounded-lg px-3 py-2 text-sm focus:outline-none"
                  placeholder="e.g. Malware keywords"
                  value={form.name}
                  onChange={e => setForm(f => ({ ...f, name: e.target.value }))}
                />
              </div>
              <div>
                <label className="text-xs text-slate-400 mb-1 block">Keywords (comma-separated)</label>
                <input
                  className="w-full bg-surface-900 border border-slate-700 rounded-lg px-3 py-2 text-sm focus:outline-none"
                  placeholder="ransomware, malware, exploit"
                  value={form.keywords}
                  onChange={e => setForm(f => ({ ...f, keywords: e.target.value }))}
                />
              </div>
              <div>
                <label className="text-xs text-slate-400 mb-1 block">Regex pattern (optional)</label>
                <input
                  className="w-full bg-surface-900 border border-slate-700 rounded-lg px-3 py-2 text-sm font-mono focus:outline-none"
                  placeholder="CVE-\d{4}-\d+"
                  value={form.regex_pattern}
                  onChange={e => setForm(f => ({ ...f, regex_pattern: e.target.value }))}
                />
              </div>
              <div>
                <label className="text-xs text-slate-400 mb-1 block">Webhook URL (optional)</label>
                <input
                  className="w-full bg-surface-900 border border-slate-700 rounded-lg px-3 py-2 text-sm focus:outline-none"
                  placeholder="https://hooks.slack.com/…"
                  value={form.notify_webhook}
                  onChange={e => setForm(f => ({ ...f, notify_webhook: e.target.value }))}
                />
              </div>
            </div>
            <div className="flex gap-2 mt-5 justify-end">
              <button onClick={() => setShowAdd(false)} className="px-4 py-2 text-sm text-slate-400">
                Cancel
              </button>
              <button
                onClick={() => createMutation.mutate()}
                disabled={!form.name || !form.keywords || !form.channel_id || createMutation.isPending}
                className="px-4 py-2 text-sm bg-brand-600 hover:bg-brand-700 text-white rounded-lg disabled:opacity-50"
              >
                {createMutation.isPending ? 'Creating…' : 'Create Alert'}
              </button>
            </div>
          </div>
        </div>
      )}

      {isLoading ? (
        <div className="space-y-2">
          {[...Array(3)].map((_, i) => <div key={i} className="h-16 bg-slate-800 rounded-xl animate-pulse" />)}
        </div>
      ) : alerts.length === 0 ? (
        <EmptyState title="No alerts" description="Create an alert to get notified when keywords appear in messages." />
      ) : (
        <div className="space-y-2">
          {alerts.map(alert => (
            <div key={alert.id} className={`card flex items-center gap-4 ${!alert.is_active ? 'opacity-50' : ''}`}>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <span className="font-medium text-sm">{alert.name}</span>
                  <span className="badge-blue">{channelName(alert.channel_id)}</span>
                </div>
                <div className="flex flex-wrap gap-1.5 mt-1">
                  {alert.keywords.map((kw, i) => (
                    <span key={i} className="text-xs bg-slate-700/50 text-slate-300 px-2 py-0.5 rounded">
                      {kw}
                    </span>
                  ))}
                  {alert.regex_pattern && (
                    <span className="text-xs font-mono bg-amber-500/10 text-amber-400 px-2 py-0.5 rounded">
                      /{alert.regex_pattern}/
                    </span>
                  )}
                </div>
              </div>
              <div className="flex-shrink-0 text-right">
                <p className="text-xs text-slate-500">{alert.match_count} matches</p>
                {alert.last_triggered_at && (
                  <p className="text-xs text-slate-600">
                    {formatDistanceToNow(new Date(alert.last_triggered_at), { addSuffix: true })}
                  </p>
                )}
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => toggleMutation.mutate(alert.id)}
                  className="text-slate-400 hover:text-brand-400 transition-colors"
                >
                  {alert.is_active ? <ToggleRight size={20} className="text-brand-400" /> : <ToggleLeft size={20} />}
                </button>
                <button
                  onClick={() => { if (confirm(`Delete alert "${alert.name}"?`)) deleteMutation.mutate(alert.id) }}
                  className="text-slate-400 hover:text-red-400 transition-colors"
                >
                  <Trash2 size={16} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
