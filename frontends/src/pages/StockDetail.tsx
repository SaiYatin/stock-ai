import { useParams } from 'react-router-dom'
import { Building2, Activity, BarChart3, ArrowLeft } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import PriceChart from '../components/PriceChart'
import RecommendationBadge from '../components/RecommendationBadge'
import { useStock, useStockPrices, useStockIndicators, useStockFinancials, useRecommendation } from '../hooks/useApi'

export default function StockDetail() {
  const { stockId } = useParams<{ stockId: string }>()
  const navigate = useNavigate()
  const { data: stock, isLoading: stockLoading } = useStock(stockId || '')
  const { data: pricesData } = useStockPrices(stockId || '')
  const { data: indicators } = useStockIndicators(stockId || '')
  const { data: financialsData } = useStockFinancials(stockId || '')
  const { data: recommendation } = useRecommendation(stockId || '')

  if (stockLoading) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
        {[...Array(4)].map((_, i) => <div key={i} className="skeleton" style={{ height: i === 1 ? 350 : 80 }} />)}
      </div>
    )
  }

  if (!stock) {
    return (
      <div className="empty-state">
        <h3>Stock not found</h3>
        <button className="btn btn-primary" onClick={() => navigate('/')}>Go to Dashboard</button>
      </div>
    )
  }

  const prices = pricesData?.prices?.map((p: any) => ({ ...p, date: p.date })) || []
  const financials = financialsData?.statements || []
  const ind = indicators || {}

  return (
    <div>
      {/* Back button + Header */}
      <button onClick={() => navigate(-1)} className="btn btn-ghost" style={{ marginBottom: 'var(--space-4)' }}>
        <ArrowLeft size={16} /> Back
      </button>

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 'var(--space-8)' }}>
        <div>
          <h1 style={{ fontSize: 'var(--font-size-3xl)', fontWeight: 800, marginBottom: 'var(--space-1)' }}>
            {stock.name}
          </h1>
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)', color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)' }}>
            <span style={{ fontWeight: 600 }}>{stock.ticker}</span>
            <span>•</span>
            <span>{stock.exchange}</span>
            {stock.sector && <><span>•</span><span>{stock.sector}</span></>}
          </div>
        </div>
        {recommendation && (
          <RecommendationBadge signal={recommendation.signal} size="lg" />
        )}
      </div>

      {/* Price Chart */}
      <div style={{ marginBottom: 'var(--space-8)' }}>
        <PriceChart data={prices} height={350} />
      </div>

      {/* Technical Indicators */}
      {(ind.sma_20 || ind.rsi_14) && (
        <div style={{ marginBottom: 'var(--space-8)' }}>
          <h2 style={{ fontSize: 'var(--font-size-xl)', fontWeight: 700, marginBottom: 'var(--space-4)' }}>
            Technical Indicators
          </h2>
          <div className="grid grid-4">
            {[
              { label: 'SMA 20', value: ind.sma_20 },
              { label: 'SMA 50', value: ind.sma_50 },
              { label: 'SMA 200', value: ind.sma_200 },
              { label: 'RSI (14)', value: ind.rsi_14, suffix: '' },
              { label: 'EMA 12', value: ind.ema_12 },
              { label: 'EMA 26', value: ind.ema_26 },
            ].filter(i => i.value != null).map(i => (
              <div key={i.label} className="glass-card" style={{ padding: 'var(--space-4)' }}>
                <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-tertiary)', marginBottom: 'var(--space-1)' }}>
                  {i.label}
                </div>
                <div style={{ fontSize: 'var(--font-size-lg)', fontWeight: 700 }}>
                  {i.label === 'RSI (14)' ? i.value?.toFixed(1) : `₹${i.value?.toLocaleString('en-IN', { minimumFractionDigits: 2 })}`}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Recommendation */}
      {recommendation && (
        <div style={{ marginBottom: 'var(--space-8)' }}>
          <h2 style={{ fontSize: 'var(--font-size-xl)', fontWeight: 700, marginBottom: 'var(--space-4)' }}>Recommendation</h2>
          <div className="glass-card" style={{ padding: 'var(--space-6)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-4)', marginBottom: 'var(--space-4)' }}>
              <RecommendationBadge signal={recommendation.signal} size="lg" />
              <span style={{ fontSize: 'var(--font-size-sm)', color: 'var(--text-secondary)' }}>
                Confidence: <strong>{recommendation.confidence_score?.toFixed(0)}%</strong>
              </span>
            </div>
            {recommendation.explanation && (
              <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)', lineHeight: 1.6 }}>
                {recommendation.explanation}
              </p>
            )}
            {recommendation.factors && (
              <div style={{ marginTop: 'var(--space-4)', display: 'flex', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
                {Object.entries(recommendation.factors).map(([key, val]: [string, any]) => (
                  <span key={key} className="badge badge-info" style={{ fontSize: 'var(--font-size-xs)' }}>
                    {key}: {typeof val === 'number' ? val.toFixed(1) : String(val)}
                  </span>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Financial Statements */}
      {financials.length > 0 && (
        <div>
          <h2 style={{ fontSize: 'var(--font-size-xl)', fontWeight: 700, marginBottom: 'var(--space-4)' }}>
            Financial Statements
          </h2>
          <div className="glass-card table-container">
            <table>
              <thead>
                <tr>
                  <th>Period</th>
                  <th style={{ textAlign: 'right' }}>Revenue</th>
                  <th style={{ textAlign: 'right' }}>Net Income</th>
                  <th style={{ textAlign: 'right' }}>EPS</th>
                  <th style={{ textAlign: 'right' }}>PE</th>
                  <th style={{ textAlign: 'right' }}>ROE</th>
                  <th style={{ textAlign: 'right' }}>D/E</th>
                </tr>
              </thead>
              <tbody>
                {financials.slice(0, 8).map((f: any) => (
                  <tr key={f.id}>
                    <td>
                      <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-secondary)' }}>
                        {f.period_type} — {f.period_end}
                      </span>
                    </td>
                    <td style={{ textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
                      {f.revenue ? `₹${(f.revenue / 10000000).toFixed(0)}Cr` : '—'}
                    </td>
                    <td style={{ textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>
                      {f.net_income ? `₹${(f.net_income / 10000000).toFixed(0)}Cr` : '—'}
                    </td>
                    <td style={{ textAlign: 'right' }}>{f.eps?.toFixed(2) ?? '—'}</td>
                    <td style={{ textAlign: 'right' }}>{f.pe_ratio?.toFixed(1) ?? '—'}</td>
                    <td style={{ textAlign: 'right' }}>{f.roe != null ? `${(f.roe * 100).toFixed(1)}%` : '—'}</td>
                    <td style={{ textAlign: 'right' }}>{f.debt_to_equity?.toFixed(2) ?? '—'}</td>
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
