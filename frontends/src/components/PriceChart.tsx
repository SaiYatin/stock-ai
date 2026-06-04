import { useState } from 'react'
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts'

interface PriceChartProps {
  data: Array<{ date: string; close: number; open?: number; high?: number; low?: number; volume?: number }>
  height?: number
  onPeriodChange?: (period: string) => void
}

const periods = ['1W', '1M', '3M', '6M', '1Y']

const CustomTooltip = ({ active, payload, label }: any) => {
  if (!active || !payload?.length) return null
  return (
    <div style={{
      background: 'var(--bg-secondary)',
      border: '1px solid var(--border-medium)',
      borderRadius: 'var(--radius-md)',
      padding: 'var(--space-3)',
      boxShadow: 'var(--shadow-lg)',
    }}>
      <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-tertiary)', marginBottom: 4 }}>{label}</div>
      <div style={{ fontSize: 'var(--font-size-sm)', fontWeight: 600, color: 'var(--text-primary)' }}>
        ₹{payload[0].value.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
      </div>
    </div>
  )
}

export default function PriceChart({ data, height = 300, onPeriodChange }: PriceChartProps) {
  const [activePeriod, setActivePeriod] = useState('1Y')

  const handlePeriod = (p: string) => {
    setActivePeriod(p)
    onPeriodChange?.(p)
  }

  const firstPrice = data?.[0]?.close ?? 0
  const lastPrice = data?.[data.length - 1]?.close ?? 0
  const isPositive = lastPrice >= firstPrice
  const lineColor = isPositive ? 'var(--color-success)' : 'var(--color-danger)'
  const fillColor = isPositive ? 'rgba(16, 185, 129, 0.1)' : 'rgba(239, 68, 68, 0.1)'

  return (
    <div className="glass-card" style={{ padding: 'var(--space-6)' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-4)' }}>
        <h3 style={{ fontSize: 'var(--font-size-base)', fontWeight: 600 }}>Price History</h3>
        <div style={{ display: 'flex', gap: 'var(--space-1)' }}>
          {periods.map(p => (
            <button
              key={p}
              onClick={() => handlePeriod(p)}
              style={{
                padding: '4px 12px',
                borderRadius: 'var(--radius-full)',
                fontSize: 'var(--font-size-xs)',
                fontWeight: 500,
                background: activePeriod === p ? 'var(--accent-gradient)' : 'var(--bg-input)',
                color: activePeriod === p ? 'white' : 'var(--text-secondary)',
                border: activePeriod === p ? 'none' : '1px solid var(--border-subtle)',
                cursor: 'pointer',
                transition: 'all var(--transition-fast)',
              }}
            >
              {p}
            </button>
          ))}
        </div>
      </div>

      {data.length === 0 ? (
        <div className="empty-state" style={{ padding: 'var(--space-8)' }}>
          <p>No price data available</p>
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={height}>
          <AreaChart data={data} margin={{ top: 5, right: 5, bottom: 5, left: 5 }}>
            <defs>
              <linearGradient id="priceGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={lineColor} stopOpacity={0.2} />
                <stop offset="100%" stopColor={lineColor} stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" />
            <XAxis
              dataKey="date"
              tick={{ fill: 'var(--text-tertiary)', fontSize: 11 }}
              axisLine={{ stroke: 'var(--border-subtle)' }}
              tickLine={false}
              interval="preserveStartEnd"
            />
            <YAxis
              tick={{ fill: 'var(--text-tertiary)', fontSize: 11 }}
              axisLine={false}
              tickLine={false}
              domain={['auto', 'auto']}
              tickFormatter={(v: number) => `₹${v.toLocaleString('en-IN')}`}
              width={70}
            />
            <Tooltip content={<CustomTooltip />} />
            <Area
              type="monotone"
              dataKey="close"
              stroke={lineColor}
              strokeWidth={2}
              fill="url(#priceGradient)"
              dot={false}
              activeDot={{ r: 4, fill: lineColor, stroke: 'var(--bg-secondary)', strokeWidth: 2 }}
            />
          </AreaChart>
        </ResponsiveContainer>
      )}
    </div>
  )
}
