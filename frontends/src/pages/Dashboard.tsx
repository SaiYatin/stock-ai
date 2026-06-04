import { IndianRupee, TrendingUp, TrendingDown, BarChart3, Activity } from 'lucide-react'
import StatsCard from '../components/StatsCard'
import HoldingsTable from '../components/HoldingsTable'
import RecommendationBadge from '../components/RecommendationBadge'
import { usePortfolioAnalytics, useHoldings, useRecommendations } from '../hooks/useApi'

export default function Dashboard() {
  const { data: analytics, isLoading: analyticsLoading } = usePortfolioAnalytics()
  const { data: holdingsData, isLoading: holdingsLoading } = useHoldings()
  const { data: recsData } = useRecommendations()

  const a = analytics || { total_value: 0, total_invested: 0, total_pnl: 0, total_pnl_pct: 0, day_change: 0, day_change_pct: 0, holdings_count: 0, top_gainers: [], top_losers: [] }
  const holdings = holdingsData?.holdings || []
  const recommendations = recsData?.recommendations?.slice(0, 5) || []

  return (
    <div>
      {/* Header */}
      <div style={{ marginBottom: 'var(--space-8)' }}>
        <h1 style={{ fontSize: 'var(--font-size-3xl)', fontWeight: 800, marginBottom: 'var(--space-1)' }}>
          Dashboard
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)' }}>
          Your portfolio at a glance
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-4" style={{ marginBottom: 'var(--space-8)' }}>
        <StatsCard
          label="Portfolio Value"
          value={a.total_value}
          format="currency"
          change={a.day_change_pct}
          icon={IndianRupee}
          decimals={0}
        />
        <StatsCard
          label="Day Change"
          value={a.day_change}
          format="currency"
          change={a.day_change_pct}
          icon={a.day_change >= 0 ? TrendingUp : TrendingDown}
          decimals={0}
        />
        <StatsCard
          label="Total P&L"
          value={a.total_pnl}
          format="currency"
          change={a.total_pnl_pct}
          icon={BarChart3}
          decimals={0}
        />
        <StatsCard
          label="Holdings"
          value={a.holdings_count}
          format="number"
          icon={Activity}
          decimals={0}
        />
      </div>

      {/* Top Movers */}
      <div className="grid grid-2" style={{ marginBottom: 'var(--space-8)' }}>
        {/* Top Gainers */}
        <div className="glass-card" style={{ padding: 'var(--space-6)' }}>
          <h3 style={{ fontSize: 'var(--font-size-base)', fontWeight: 600, marginBottom: 'var(--space-4)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
            <TrendingUp size={18} style={{ color: 'var(--color-success)' }} /> Top Gainers
          </h3>
          {(a.top_gainers?.length ?? 0) === 0 ? (
            <p style={{ color: 'var(--text-tertiary)', fontSize: 'var(--font-size-sm)' }}>No data yet</p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              {(a.top_gainers || []).slice(0, 5).map((g: any, i: number) => (
                <div key={i} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <span style={{ fontWeight: 500, fontSize: 'var(--font-size-sm)' }}>{g.ticker || g.name}</span>
                  </div>
                  <span style={{ color: 'var(--color-success)', fontWeight: 600, fontSize: 'var(--font-size-sm)' }}>
                    +{(g.pnl_pct || g.change_pct || 0).toFixed(2)}%
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Top Losers */}
        <div className="glass-card" style={{ padding: 'var(--space-6)' }}>
          <h3 style={{ fontSize: 'var(--font-size-base)', fontWeight: 600, marginBottom: 'var(--space-4)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
            <TrendingDown size={18} style={{ color: 'var(--color-danger)' }} /> Top Losers
          </h3>
          {(a.top_losers?.length ?? 0) === 0 ? (
            <p style={{ color: 'var(--text-tertiary)', fontSize: 'var(--font-size-sm)' }}>No data yet</p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              {(a.top_losers || []).slice(0, 5).map((g: any, i: number) => (
                <div key={i} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <span style={{ fontWeight: 500, fontSize: 'var(--font-size-sm)' }}>{g.ticker || g.name}</span>
                  </div>
                  <span style={{ color: 'var(--color-danger)', fontWeight: 600, fontSize: 'var(--font-size-sm)' }}>
                    {(g.pnl_pct || g.change_pct || 0).toFixed(2)}%
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Holdings Preview */}
      <div style={{ marginBottom: 'var(--space-8)' }}>
        <h2 style={{ fontSize: 'var(--font-size-xl)', fontWeight: 700, marginBottom: 'var(--space-4)' }}>Holdings</h2>
        <HoldingsTable holdings={holdings} loading={holdingsLoading} />
      </div>

      {/* Recent Recommendations */}
      {recommendations.length > 0 && (
        <div>
          <h2 style={{ fontSize: 'var(--font-size-xl)', fontWeight: 700, marginBottom: 'var(--space-4)' }}>
            Recent Recommendations
          </h2>
          <div className="glass-card table-container">
            <table>
              <thead>
                <tr>
                  <th>Stock</th>
                  <th>Signal</th>
                  <th style={{ textAlign: 'right' }}>Confidence</th>
                  <th>Explanation</th>
                </tr>
              </thead>
              <tbody>
                {recommendations.map((r: any) => (
                  <tr key={r.id}>
                    <td style={{ fontWeight: 600 }}>{r.ticker || r.stock_name || '—'}</td>
                    <td><RecommendationBadge signal={r.signal} /></td>
                    <td style={{ textAlign: 'right' }}>{r.confidence_score?.toFixed(0)}%</td>
                    <td style={{ color: 'var(--text-secondary)', fontSize: 'var(--font-size-xs)', maxWidth: 300, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {r.explanation || '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
