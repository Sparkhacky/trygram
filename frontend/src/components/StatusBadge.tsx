const STATUS_MAP: Record<string, string> = {
  active: 'badge-green',
  pending: 'badge-yellow',
  paused: 'badge-blue',
  error: 'badge-red',
  success: 'badge-green',
  running: 'badge-yellow',
}

export default function StatusBadge({ status }: { status: string }) {
  const cls = STATUS_MAP[status] ?? 'badge-blue'
  return <span className={cls}>{status}</span>
}
