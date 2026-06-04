import { Shield, AlertTriangle, TrendingUp } from 'lucide-react'
import SectorDonut from '../components/SectorDonut'
import StatsCard from '../components/StatsCard'
import { useSectorAllocation, useConcentrationRisk, usePortfolioAnalytics } from '../hooks/useApi'

export default function Analytics() {
  const { data: sectorsData } = useSectorAllocation()
  const { data: concentrationData } = useConcentrationRisk()
  const { data: analytics } = usePortfolioAnalytics()

  const sectors = sectorsData?.sectors || []
  const concentration = concentrationData || { positions: [], herfindahl_index: 0, top_3_weight: 0, risk_level: 'N/A' }
  const a = analytics || { total_value: 0, total_pnl: 0, total_pnl_pct: 0, holdings_count: 0 }

  const riskColor = concentration.risk_level === 'High' ? 'var(--color-danger)' :
    concentration.risk_level === 'Medium' ? 'var(--color-warning)' : 'var(--color-success)'

  return (
    <div>
      {/* Header */}
      <div style={{ marginBottom: 'var(--space-8)' }}>
        <h1 style={{ fontSize: 'var(--font-size-3xl)', fontWeight: 800, marginBottom: 'var(--space-1)' }}>Analytics</h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)' }}>Portfolio analysis and risk metrics</p>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-3" style={{ marginBottom: 'var(--space-8)' }}>
        <StatsCard label="Portfolio Value" value={a.total_value} format="currency" icon={TrendingUp} decimals={0} />
        <StatsCard label="Total P&L" value={a.total_pnl} format="currency" change={a.total_pnl_pct} icon={TrendingUp} decimals={0} />
        <StatsCard label="Holdings" value={a.holdings_count} format="number" icon={Shield} decimals={0} />
      </div>

      {/* Sector + Concentration */}
      <div className="grid grid-2" style={{ marginBottom: 'var(--space-8)' }}>
        <SectorDonut data={sectors} totalValue={a.total_value} />

        {/* Concentration Risk */}
        <div className="glass-card" style={{ padding: 'var(--space-6)' }}>
          <h3 style={{ fontSize: 'var(--font-size-base)', fontWeight: 600, marginBottom: 'var(--space-4)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
            <Shield size={18} /> Concentration Risk
          </h3>

          <div style={{ display: 'flex', gap: 'var(--space-6)', marginBottom: 'var(--space-6)' }}>
            <div>
              <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-tertiary)', marginBottom: 2 }}>Risk Level</div>
              <div style={{ fontSize: 'var(--font-size-xl)', fontWeight: 700, color: riskColor }}>
                {concentration.risk_level}
              </div>
            </div>
            <div>
              <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-tertiary)', marginBottom: 2 }}>HHI Index</div>
              <div style={{ fontSize: 'var(--font-size-xl)', fontWeight: 700 }}>
                {(concentration.herfindahl_index * 10000).toFixed(0)}
              </div>
            </div>
            <div>
              <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-tertiary)', marginBottom: 2 }}>Top 3 Weight</div>
              <div style={{ fontSize: 'var(--font-size-xl)', fontWeight: 700 }}>
                {(concentration.top_3_weight * 100).toFixed(1)}%
              </div>
            </div>
          </div>

          {/* Position Bars */}
          {(concentration.positions || []).slice(0, 8).map((p: any, i: number) => (
            <div key={i} style={{ marginBottom: 'var(--space-3)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 2 }}>
                <span style={{ fontSize: 'var(--font-size-xs)', fontWeight: 500 }}>{p.ticker || p.name}</span>
                <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-tertiary)' }}>
                  {((p.weight || 0) * 100).toFixed(1)}%
                </span>
              </div>
              <div style={{ height: 6, borderRadius: 3, background: 'var(--bg-card-hover)', overflow: 'hidden' }}>
                <div style={{
                  height: '100%',
                  width: `${Math.min((p.weight || 0) * 100, 100)}%`,
                  background: 'var(--accent-gradient)',
                  borderRadius: 3,
                  transition: 'width var(--transition-slow)',
                }} />
              </div>
            </div>
          ))}

          {concentration.top_3_weight > 0.6 && (
            <div style={{
              marginTop: 'var(--space-4)',
              padding: 'var(--space-3)',
              borderRadius: 'var(--radius-md)',
              background: 'var(--color-warning-bg)',
              display: 'flex',
              alignItems: 'center',
              gap: 'var(--space-2)',
              fontSize: 'var(--font-size-xs)',
              color: 'var(--color-warning)',
            }}>
              <AlertTriangle size={14} />
              Your portfolio is highly concentrated. Consider diversifying.
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
