import { useNavigate } from 'react-router-dom'
import { TrendingUp, TrendingDown, Package } from 'lucide-react'

interface Holding {
  id: string
  stock_id: string
  ticker?: string
  stock_name?: string
  sector?: string
  quantity: number
  avg_buy_price: number
  current_price?: number
  current_value?: number
  invested_value?: number
  unrealized_pnl?: number
  unrealized_pnl_pct?: number
}

interface HoldingsTableProps {
  holdings: Holding[]
  loading?: boolean
}

export default function HoldingsTable({ holdings, loading }: HoldingsTableProps) {
  const navigate = useNavigate()

  if (loading) {
    return (
      <div className="glass-card" style={{ padding: 'var(--space-6)' }}>
        {[...Array(5)].map((_, i) => (
          <div key={i} className="skeleton" style={{ height: 48, marginBottom: 'var(--space-2)' }} />
        ))}
      </div>
    )
  }

  if (!holdings.length) {
    return (
      <div className="glass-card empty-state">
        <Package size={48} />
        <h3>No holdings yet</h3>
        <p>Add your first transaction to start tracking your portfolio</p>
      </div>
    )
  }

  return (
    <div className="table-container glass-card" style={{ overflow: 'hidden' }}>
      <table>
        <thead>
          <tr>
            <th>Stock</th>
            <th style={{ textAlign: 'right' }}>Qty</th>
            <th style={{ textAlign: 'right' }}>Avg Price</th>
            <th style={{ textAlign: 'right' }}>Current</th>
            <th style={{ textAlign: 'right' }}>Value</th>
            <th style={{ textAlign: 'right' }}>P&L</th>
            <th style={{ textAlign: 'right' }}>P&L %</th>
          </tr>
        </thead>
        <tbody>
          {holdings.map(h => {
            const pnl = h.unrealized_pnl ?? 0
            const pnlPct = h.unrealized_pnl_pct ?? 0
            const isPositive = pnl >= 0
            return (
              <tr
                key={h.id}
                onClick={() => navigate(`/stocks/${h.stock_id}`)}
                style={{ cursor: 'pointer' }}
              >
                <td>
                  <div style={{ display: 'flex', flexDirection: 'column' }}>
                    <span style={{ fontWeight: 600, fontSize: 'var(--font-size-sm)' }}>
                      {h.stock_name || h.ticker || 'Unknown'}
                    </span>
                    <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-tertiary)' }}>
                      {h.ticker} {h.sector && `• ${h.sector}`}
                    </span>
                  </div>
                </td>
                <td style={{ textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
                  {h.quantity.toLocaleString('en-IN')}
                </td>
                <td style={{ textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
                  ₹{h.avg_buy_price.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                </td>
                <td style={{ textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
                  {h.current_price
                    ? `₹${h.current_price.toLocaleString('en-IN', { minimumFractionDigits: 2 })}`
                    : <span style={{ color: 'var(--text-tertiary)', fontSize: 'var(--font-size-xs)' }}>Syncing…</span>}
                </td>
                <td style={{ textAlign: 'right', fontWeight: 500, fontVariantNumeric: 'tabular-nums' }}>
                  {h.current_value
                    ? `₹${h.current_value.toLocaleString('en-IN', { minimumFractionDigits: 2 })}`
                    : h.invested_value
                      ? <span style={{ color: 'var(--text-tertiary)' }}>₹{h.invested_value.toLocaleString('en-IN', { minimumFractionDigits: 2 })}</span>
                      : '—'}
                </td>
                <td style={{
                  textAlign: 'right',
                  color: isPositive ? 'var(--color-success)' : 'var(--color-danger)',
                  fontWeight: 600,
                  fontVariantNumeric: 'tabular-nums',
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: 4 }}>
                    {isPositive ? <TrendingUp size={14} /> : <TrendingDown size={14} />}
                    {pnl >= 0 ? '+' : ''}₹{Math.abs(pnl).toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                  </div>
                </td>
                <td style={{
                  textAlign: 'right',
                  fontVariantNumeric: 'tabular-nums',
                }}>
                  <span style={{
                    padding: '2px 8px',
                    borderRadius: 'var(--radius-full)',
                    fontSize: 'var(--font-size-xs)',
                    fontWeight: 600,
                    color: isPositive ? 'var(--color-success)' : 'var(--color-danger)',
                    background: isPositive ? 'var(--color-success-bg)' : 'var(--color-danger-bg)',
                  }}>
                    {pnlPct >= 0 ? '+' : ''}{pnlPct.toFixed(2)}%
                  </span>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
