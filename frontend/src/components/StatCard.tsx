interface Props {
  label: string
  value: string | number
  sub?: string
  accent?: 'default' | 'red' | 'green' | 'yellow'
}

const accentMap = {
  default: 'text-brand-400',
  red: 'text-red-400',
  green: 'text-emerald-400',
  yellow: 'text-amber-400',
}

export default function StatCard({ label, value, sub, accent = 'default' }: Props) {
  return (
    <div className="card flex flex-col gap-1">
      <p className="text-xs text-slate-500 uppercase tracking-wider">{label}</p>
      <p className={`text-3xl font-bold ${accentMap[accent]}`}>{value.toLocaleString()}</p>
      {sub && <p className="text-xs text-slate-500">{sub}</p>}
    </div>
  )
}
