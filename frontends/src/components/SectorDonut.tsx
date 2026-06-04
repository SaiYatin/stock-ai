import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend } from 'recharts'

const COLORS = [
  '#6366f1', '#8b5cf6', '#ec4899', '#14b8a6', '#f59e0b',
  '#3b82f6', '#10b981', '#ef4444', '#06b6d4', '#84cc16',
]

interface SectorDonutProps {
  data: Array<{ name: string; value: number; percentage?: number }>
  totalValue?: number
}

const CustomTooltip = ({ active, payload }: any) => {
  if (!active || !payload?.length) return null
  const d = payload[0]
  return (
    <div style={{
      background: 'var(--bg-secondary)',
      border: '1px solid var(--border-medium)',
      borderRadius: 'var(--radius-md)',
      padding: 'var(--space-3)',
      boxShadow: 'var(--shadow-lg)',
    }}>
      <div style={{ fontSize: 'var(--font-size-sm)', fontWeight: 600, color: d.payload.fill, marginBottom: 2 }}>
        {d.name}
      </div>
      <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-secondary)' }}>
        ₹{d.value.toLocaleString('en-IN', { minimumFractionDigits: 0 })}
      </div>
    </div>
  )
}

export default function SectorDonut({ data, totalValue }: SectorDonutProps) {
  if (!data.length) {
    return (
      <div className="glass-card empty-state" style={{ padding: 'var(--space-8)' }}>
        <p>No sector data available</p>
      </div>
    )
  }

  return (
    <div className="glass-card" style={{ padding: 'var(--space-6)' }}>
      <h3 style={{ fontSize: 'var(--font-size-base)', fontWeight: 600, marginBottom: 'var(--space-4)' }}>
        Sector Allocation
      </h3>
      <div style={{ position: 'relative' }}>
        <ResponsiveContainer width="100%" height={280}>
          <PieChart>
            <Pie
              data={data}
              cx="50%"
              cy="50%"
              innerRadius={70}
              outerRadius={110}
              paddingAngle={2}
              dataKey="value"
              stroke="none"
            >
              {data.map((_, i) => (
                <Cell key={i} fill={COLORS[i % COLORS.length]} />
              ))}
            </Pie>
            <Tooltip content={<CustomTooltip />} />
          </PieChart>
        </ResponsiveContainer>
        {/* Center label */}
        {totalValue !== undefined && (
          <div style={{
            position: 'absolute',
            top: '50%',
            left: '50%',
            transform: 'translate(-50%, -50%)',
            textAlign: 'center',
          }}>
            <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-tertiary)' }}>Total</div>
            <div style={{ fontSize: 'var(--font-size-lg)', fontWeight: 700 }}>
              ₹{(totalValue / 100000).toFixed(1)}L
            </div>
          </div>
        )}
      </div>
      {/* Legend */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-3)', marginTop: 'var(--space-4)' }}>
        {data.map((d, i) => (
          <div key={d.name} style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', fontSize: 'var(--font-size-xs)' }}>
            <div style={{ width: 8, height: 8, borderRadius: '50%', background: COLORS[i % COLORS.length] }} />
            <span style={{ color: 'var(--text-secondary)' }}>{d.name}</span>
            {d.percentage !== undefined && (
              <span style={{ color: 'var(--text-tertiary)' }}>({d.percentage.toFixed(1)}%)</span>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
