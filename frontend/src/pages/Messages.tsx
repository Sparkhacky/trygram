import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useSearchParams } from 'react-router-dom'
import { messagesApi, channelsApi } from '../api/client'
import PageHeader from '../components/PageHeader'
import EmptyState from '../components/EmptyState'
import { formatDistanceToNow } from 'date-fns'
import { Eye, Forward, MessageSquare, Link, Hash, AtSign } from 'lucide-react'

export default function Messages() {
  const [searchParams, setSearchParams] = useSearchParams()
  const channelId = searchParams.get('channel_id')
    ? Number(searchParams.get('channel_id'))
    : undefined
  const [page, setPage] = useState(0)
  const limit = 50

  const { data: messages = [], isLoading } = useQuery({
    queryKey: ['messages', channelId, page],
    queryFn: () => messagesApi.list(channelId, page * limit, limit),
    refetchInterval: 60_000,
  })

  const { data: channels = [] } = useQuery({
    queryKey: ['channels'],
    queryFn: () => channelsApi.list(),
  })

  const channelMap = Object.fromEntries(channels.map(c => [c.id, c]))

  return (
    <div className="p-8">
      <PageHeader
        title="Messages"
        description="Scraped Telegram messages"
        action={
          <select
            className="bg-surface-800 border border-slate-700 text-sm rounded-lg px-3 py-2 focus:outline-none focus:border-brand-500"
            value={channelId ?? ''}
            onChange={e => {
              setPage(0)
              setSearchParams(e.target.value ? { channel_id: e.target.value } : {})
            }}
          >
            <option value="">All channels</option>
            {channels.map(c => (
              <option key={c.id} value={c.id}>
                {c.title}
              </option>
            ))}
          </select>
        }
      />

      {isLoading ? (
        <div className="space-y-2">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="h-28 bg-slate-800 rounded-xl animate-pulse" />
          ))}
        </div>
      ) : messages.length === 0 ? (
        <EmptyState title="No messages" description="Messages will appear here once channels are scraped." />
      ) : (
        <>
          <div className="space-y-2">
            {messages.map(msg => (
              <div key={msg.id} className="card">
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-xs font-medium text-brand-400">
                        {channelMap[msg.channel_id]?.title ?? `#${msg.channel_id}`}
                      </span>
                      {msg.sender_username && (
                        <span className="text-xs text-slate-500">@{msg.sender_username}</span>
                      )}
                      {msg.is_forwarded && (
                        <span className="badge-blue">forwarded</span>
                      )}
                      {msg.has_media && (
                        <span className="badge-yellow">{msg.media_type || 'media'}</span>
                      )}
                    </div>
                    <p className="text-sm text-slate-300 leading-relaxed line-clamp-3">
                      {msg.text || <em className="text-slate-600">No text content</em>}
                    </p>
                    {/* Links / tags */}
                    {(msg.links?.length > 0 || msg.hashtags?.length > 0 || msg.mentions?.length > 0) && (
                      <div className="flex flex-wrap gap-2 mt-2">
                        {msg.links?.slice(0, 3).map((l, i) => (
                          <span key={i} className="flex items-center gap-1 text-xs text-blue-400 truncate max-w-[200px]">
                            <Link size={10} /> {l}
                          </span>
                        ))}
                        {msg.hashtags?.map((h, i) => (
                          <span key={i} className="flex items-center gap-1 text-xs text-slate-500">
                            <Hash size={10} /> {h}
                          </span>
                        ))}
                        {msg.mentions?.map((m, i) => (
                          <span key={i} className="flex items-center gap-1 text-xs text-slate-500">
                            <AtSign size={10} /> {m}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                  <div className="flex-shrink-0 text-right space-y-1">
                    <p className="text-xs text-slate-500">
                      {formatDistanceToNow(new Date(msg.message_date), { addSuffix: true })}
                    </p>
                    <div className="flex items-center gap-2 justify-end text-xs text-slate-500">
                      <span className="flex items-center gap-1">
                        <Eye size={10} /> {msg.views}
                      </span>
                      <span className="flex items-center gap-1">
                        <Forward size={10} /> {msg.forwards}
                      </span>
                      <span className="flex items-center gap-1">
                        <MessageSquare size={10} /> {msg.replies}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Pagination */}
          <div className="flex justify-between items-center mt-4">
            <button
              onClick={() => setPage(p => Math.max(0, p - 1))}
              disabled={page === 0}
              className="px-3 py-1.5 text-sm text-slate-400 disabled:opacity-30 hover:text-slate-200"
            >
              Previous
            </button>
            <span className="text-xs text-slate-500">Page {page + 1}</span>
            <button
              onClick={() => setPage(p => p + 1)}
              disabled={messages.length < limit}
              className="px-3 py-1.5 text-sm text-slate-400 disabled:opacity-30 hover:text-slate-200"
            >
              Next
            </button>
          </div>
        </>
      )}
    </div>
  )
}
