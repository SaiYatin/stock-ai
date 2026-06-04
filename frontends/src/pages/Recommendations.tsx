import { useState } from 'react'
import { RefreshCw, ChevronDown, ChevronUp } from 'lucide-react'
import RecommendationBadge from '../components/RecommendationBadge'
import { useRecommendations, useRefreshRecommendations } from '../hooks/useApi'

const FACTOR_LABELS: Record<string, string> = {
  pe_ratio: 'PE Ratio',
  pb_ratio: 'PB Ratio',
  rsi_signal: 'RSI Signal',
  rsi: 'RSI',
  macd_signal: 'MACD Signal',
  macd: 'MACD',
  sma_crossover: 'SMA Crossover',
  ema_crossover: 'EMA Crossover',
  moving_average: 'Moving Average',
  revenue_growth: 'Revenue Growth',
  profit_growth: 'Profit Growth',
  debt_to_equity: 'Debt to Equity',
  roe: 'ROE',
  roce: 'ROCE',
  promoter_holding: 'Promoter Holding',
  dividend_yield: 'Dividend Yield',
  eps_growth: 'EPS Growth',
  book_value: 'Book Value',
  market_cap: 'Market Cap',
  sector_outlook: 'Sector Outlook',
  volume_trend: 'Volume Trend',
  price_trend: 'Price Trend',
  bollinger: 'Bollinger Bands',
  support_resistance: 'Support/Resistance',
  trend: 'Trend',
  valuation: 'Valuation',
  momentum: 'Momentum',
  fundamentals: 'Fundamentals',
  technicals: 'Technicals',
}

const formatFactorKey = (key: string): string =>
  FACTOR_LABELS[key] || key.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())

const POSITIVE_SIGNALS = ['undervalued', 'oversold', 'uptrend', 'golden cross', 'bullish', 'strong', 'buy', 'good', 'positive', 'high']
const NEGATIVE_SIGNALS = ['overvalued', 'overbought', 'downtrend', 'death cross', 'bearish', 'weak', 'sell', 'poor', 'negative', 'low']

const getFactorColor = (val: any): string => {
  if (typeof val === 'number') {
    return val > 0 ? 'var(--color-success)' : val < 0 ? 'var(--color-danger)' : 'var(--text-primary)'
  }
  const str = String(val).toLowerCase()
  if (POSITIVE_SIGNALS.some(s => str.includes(s))) return 'var(--color-success)'
  if (NEGATIVE_SIGNALS.some(s => str.includes(s))) return 'var(--color-danger)'
  return 'var(--text-primary)'
}

export default function Recommendations() {
  const { data, isLoading } = useRecommendations()
  const refresh = useRefreshRecommendations()
  const [expandedId, setExpandedId] = useState<string | null>(null)

  const recommendations = data?.recommendations || []

  return (
    <div>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-8)' }}>
        <div>
          <h1 style={{ fontSize: 'var(--font-size-3xl)', fontWeight: 800, marginBottom: 'var(--space-1)' }}>Recommendations</h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)' }}>
            Deterministic analysis based on fundamentals and technicals
          </p>
        </div>
        <button
          className="btn btn-primary"
          onClick={() => refresh.mutate()}
          disabled={refresh.isPending}
        >
          <RefreshCw size={16} className={refresh.isPending ? 'spinning' : ''} />
          {refresh.isPending ? 'Computing...' : 'Refresh All'}
        </button>
      </div>

      {isLoading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
          {[...Array(5)].map((_, i) => <div key={i} className="skeleton" style={{ height: 64 }} />)}
        </div>
      ) : recommendations.length === 0 ? (
        <div className="glass-card empty-state">
          <h3>No recommendations yet</h3>
          <p>Add stocks and transactions, then click "Refresh All" to generate recommendations</p>
        </div>
      ) : (
        <div className="glass-card table-container">
          <table>
            <thead>
              <tr>
                <th>Stock</th>
                <th>Signal</th>
                <th style={{ textAlign: 'right' }}>Confidence</th>
                <th>Key Factors</th>
                <th style={{ textAlign: 'right' }}>Computed</th>
                <th style={{ width: 40 }}></th>
              </tr>
            </thead>
            <tbody>
              {recommendations.map((r: any) => (
                <>
                  <tr key={r.id} onClick={() => setExpandedId(expandedId === r.id ? null : r.id)} style={{ cursor: 'pointer' }}>
                    <td>
                      <div style={{ display: 'flex', flexDirection: 'column' }}>
                        <span style={{ fontWeight: 600 }}>{r.stock_name || r.ticker || '—'}</span>
                        <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-tertiary)' }}>{r.ticker}</span>
                      </div>
                    </td>
                    <td><RecommendationBadge signal={r.signal} /></td>
                    <td style={{ textAlign: 'right' }}>
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: 'var(--space-2)' }}>
                        <div style={{
                          width: 60,
                          height: 6,
                          borderRadius: 3,
                          background: 'var(--bg-card-hover)',
                          overflow: 'hidden',
                        }}>
                          <div style={{
                            height: '100%',
                            width: `${r.confidence_score || 0}%`,
                            background: (r.confidence_score || 0) >= 60 ? 'var(--color-success)' : (r.confidence_score || 0) >= 40 ? 'var(--color-warning)' : 'var(--color-danger)',
                            borderRadius: 3,
                          }} />
                        </div>
                        <span style={{ fontWeight: 600, fontVariantNumeric: 'tabular-nums', minWidth: 36 }}>
                          {r.confidence_score?.toFixed(0)}%
                        </span>
                      </div>
                    </td>
                    <td>
                      <div style={{ display: 'flex', gap: 'var(--space-1)', flexWrap: 'wrap' }}>
                        {r.factors && Object.entries(r.factors).slice(0, 3).map(([key, val]: [string, any]) => (
                          <span key={key} style={{
                            padding: '1px 6px',
                            borderRadius: 'var(--radius-full)',
                            fontSize: 10,
                            background: 'var(--bg-card-hover)',
                            color: getFactorColor(val),
                            fontWeight: 500,
                          }}>
                            {formatFactorKey(key)}: {typeof val === 'number' ? val.toFixed(1) : String(val)}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td style={{ textAlign: 'right', fontSize: 'var(--font-size-xs)', color: 'var(--text-tertiary)' }}>
                      {r.computed_at ? new Date(r.computed_at).toLocaleDateString('en-IN') : '—'}
                    </td>
                    <td>
                      {expandedId === r.id ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                    </td>
                  </tr>
                  {expandedId === r.id && (
                    <tr key={`${r.id}-detail`}>
                      <td colSpan={6} style={{ padding: 0, border: 'none' }}>
                        <div style={{
                          margin: 'var(--space-2) var(--space-4) var(--space-4)',
                          padding: 'var(--space-5)',
                          borderRadius: 'var(--radius-lg)',
                          background: 'var(--bg-card)',
                          border: '1px solid var(--border-color)',
                        }}>
                          {r.explanation && (
                            <div style={{ marginBottom: r.factors ? 'var(--space-4)' : 0 }}>
                              <h4 style={{ fontSize: 'var(--font-size-xs)', fontWeight: 600, color: 'var(--text-tertiary)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 'var(--space-2)' }}>
                                Analysis
                              </h4>
                              <p style={{
                                color: 'var(--text-secondary)',
                                fontSize: 'var(--font-size-sm)',
                                lineHeight: 1.7,
                                whiteSpace: 'pre-line',
                                margin: 0,
                              }}>
                                {r.explanation}
                              </p>
                            </div>
                          )}
                          {r.factors && (
                            <div>
                              <h4 style={{ fontSize: 'var(--font-size-xs)', fontWeight: 600, color: 'var(--text-tertiary)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 'var(--space-3)' }}>
                                Factor Breakdown
                              </h4>
                              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: 'var(--space-2)' }}>
                                {Object.entries(r.factors).map(([key, val]: [string, any]) => (
                                  <div key={key} style={{
                                    padding: 'var(--space-3)',
                                    borderRadius: 'var(--radius-md)',
                                    background: 'var(--bg-input)',
                                    display: 'flex',
                                    flexDirection: 'column',
                                    gap: 2,
                                  }}>
                                    <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-tertiary)', fontWeight: 500 }}>
                                      {formatFactorKey(key)}
                                    </span>
                                    <span style={{
                                      fontWeight: 600,
                                      fontSize: 'var(--font-size-sm)',
                                      color: getFactorColor(val),
                                    }}>
                                      {typeof val === 'number' ? val.toFixed(2) : String(val)}
                                    </span>
                                  </div>
                                ))}
                              </div>
                            </div>
                          )}
                        </div>
                      </td>
                    </tr>
                  )}
                </>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <style>{`
        .spinning { animation: spin 1s linear infinite; }
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
      `}</style>
    </div>
  )
}
