import { useState, useRef } from 'react'
import { useQuery } from '@tanstack/react-query'
import { messagesApi, channelsApi } from '../api/client'
import { Search, Eye, Forward, MessageSquare } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'

export default function SearchPage() {
  const [query, setQuery] = useState('')
  const [submitted, setSubmitted] = useState('')
  const [page, setPage] = useState(0)
  const limit = 50

  const inputRef = useRef<HTMLInputElement>(null)

  const { data: channels = [] } = useQuery({
    queryKey: ['channels'],
    queryFn: () => channelsApi.list(),
  })

  const channelMap = Object.fromEntries(channels.map(c => [c.id, c]))

  const { data, isLoading, isFetching } = useQuery({
    queryKey: ['search', submitted, page],
    queryFn: () => messagesApi.search(submitted, undefined, limit, page * limit),
    enabled: submitted.length >= 2,
  })

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    if (query.trim().length < 2) return
    setPage(0)
    setSubmitted(query.trim())
  }

  return (
    <div className="p-8">
      <div className="mb-6">
        <h1 className="text-xl font-semibold">Search Messages</h1>
        <p className="text-sm text-slate-400 mt-0.5">Full-text search across all scraped messages</p>
      </div>

      <form onSubmit={handleSearch} className="flex gap-2 mb-6">
        <div className="relative flex-1">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
          <input
            ref={inputRef}
            type="text"
            className="w-full bg-surface-800 border border-slate-700 rounded-lg pl-9 pr-4 py-2.5 text-sm focus:outline-none focus:border-brand-500 placeholder:text-slate-600"
            placeholder="Search keywords, domains, hashtags…"
            value={query}
            onChange={e => setQuery(e.target.value)}
          />
        </div>
        <button
          type="submit"
          disabled={query.trim().length < 2}
          className="px-5 py-2.5 bg-brand-600 hover:bg-brand-700 text-white text-sm rounded-lg disabled:opacity-40 transition-colors"
        >
          Search
        </button>
      </form>

      {/* Results */}
      {submitted && (
        <>
          <div className="flex items-center justify-between mb-3">
            <p className="text-sm text-slate-400">
              {data ? `${data.total.toLocaleString()} results for ` : ''}
              {data && <strong className="text-slate-200">"{submitted}"</strong>}
            </p>
            {isFetching && <span className="text-xs text-slate-500 animate-pulse">Searching…</span>}
          </div>

          {isLoading ? (
            <div className="space-y-2">
              {[...Array(5)].map((_, i) => (
                <div key={i} className="h-20 bg-slate-800 rounded-xl animate-pulse" />
              ))}
            </div>
          ) : data?.results.length === 0 ? (
            <div className="text-center py-16 text-slate-500">
              <Search size={32} className="mx-auto mb-3 opacity-30" />
              <p>No results found for "{submitted}"</p>
            </div>
          ) : (
            <>
              <div className="space-y-2">
                {data?.results.map(msg => {
                  const highlighted = msg.text?.replace(
                    new RegExp(`(${submitted})`, 'gi'),
                    '<mark class="bg-brand-500/30 text-brand-300 rounded px-0.5">$1</mark>'
                  )
                  return (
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
                          </div>
                          <p
                            className="text-sm text-slate-300 leading-relaxed"
                            dangerouslySetInnerHTML={{ __html: highlighted || '' }}
                          />
                        </div>
                        <div className="flex-shrink-0 text-right">
                          <p className="text-xs text-slate-500">
                            {formatDistanceToNow(new Date(msg.message_date), { addSuffix: true })}
                          </p>
                          <div className="flex items-center gap-2 mt-1 justify-end text-xs text-slate-500">
                            <span className="flex items-center gap-1"><Eye size={10} /> {msg.views}</span>
                            <span className="flex items-center gap-1"><Forward size={10} /> {msg.forwards}</span>
                            <span className="flex items-center gap-1"><MessageSquare size={10} /> {msg.replies}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  )
                })}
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
                  disabled={(data?.results.length ?? 0) < limit}
                  className="px-3 py-1.5 text-sm text-slate-400 disabled:opacity-30 hover:text-slate-200"
                >
                  Next
                </button>
              </div>
            </>
          )}
        </>
      )}

      {!submitted && (
        <div className="text-center py-20">
          <Search size={40} className="mx-auto mb-3 text-slate-700" />
          <p className="text-slate-500">Enter a keyword to search across all messages</p>
          <p className="text-xs text-slate-600 mt-1">Supports plain text, domains, hashtags, @mentions</p>
        </div>
      )}
    </div>
  )
}
