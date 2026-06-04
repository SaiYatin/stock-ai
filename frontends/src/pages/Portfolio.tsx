import { useState } from 'react'
import { Plus, IndianRupee, TrendingUp, BarChart3 } from 'lucide-react'
import StatsCard from '../components/StatsCard'
import HoldingsTable from '../components/HoldingsTable'
import TransactionModal from '../components/TransactionModal'
import { useHoldings, useTransactions, usePortfolioSummary } from '../hooks/useApi'

export default function Portfolio() {
  const [modalOpen, setModalOpen] = useState(false)
  const { data: holdingsData, isLoading: holdingsLoading } = useHoldings()
  const { data: txData } = useTransactions({ limit: 20 })
  const { data: summary } = usePortfolioSummary()

  const holdings = holdingsData?.holdings || []
  const transactions = txData?.transactions || []
  const s = summary || { total_value: 0, total_invested: 0, total_pnl: 0, total_pnl_pct: 0 }

  return (
    <div>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-8)' }}>
        <div>
          <h1 style={{ fontSize: 'var(--font-size-3xl)', fontWeight: 800, marginBottom: 'var(--space-1)' }}>Portfolio</h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)' }}>Manage your holdings and transactions</p>
        </div>
        <button className="btn btn-primary" onClick={() => setModalOpen(true)}>
          <Plus size={18} /> Add Transaction
        </button>
      </div>

      {/* Summary Stats */}
      <div className="grid grid-3" style={{ marginBottom: 'var(--space-8)' }}>
        <StatsCard label="Total Value" value={s.total_value} format="currency" icon={IndianRupee} decimals={0} />
        <StatsCard label="Total Invested" value={s.total_invested} format="currency" icon={BarChart3} decimals={0} />
        <StatsCard label="Total P&L" value={s.total_pnl} format="currency" change={s.total_pnl_pct} icon={TrendingUp} decimals={0} />
      </div>

      {/* Holdings Table */}
      <div style={{ marginBottom: 'var(--space-8)' }}>
        <h2 style={{ fontSize: 'var(--font-size-xl)', fontWeight: 700, marginBottom: 'var(--space-4)' }}>Current Holdings</h2>
        <HoldingsTable holdings={holdings} loading={holdingsLoading} />
      </div>

      {/* Transaction History */}
      <div>
        <h2 style={{ fontSize: 'var(--font-size-xl)', fontWeight: 700, marginBottom: 'var(--space-4)' }}>Recent Transactions</h2>
        {transactions.length === 0 ? (
          <div className="glass-card empty-state">
            <p>No transactions recorded yet</p>
          </div>
        ) : (
          <div className="glass-card table-container">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Stock</th>
                  <th>Type</th>
                  <th style={{ textAlign: 'right' }}>Qty</th>
                  <th style={{ textAlign: 'right' }}>Price</th>
                  <th style={{ textAlign: 'right' }}>Total</th>
                  <th>Notes</th>
                </tr>
              </thead>
              <tbody>
                {transactions.map((tx: any) => (
                  <tr key={tx.id}>
                    <td style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-secondary)' }}>
                      {new Date(tx.transacted_at).toLocaleDateString('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })}
                    </td>
                    <td style={{ fontWeight: 500 }}>{tx.ticker || tx.stock_name || '—'}</td>
                    <td>
                      <span className={`badge ${tx.type === 'BUY' ? 'badge-success' : 'badge-danger'}`}>
                        {tx.type}
                      </span>
                    </td>
                    <td style={{ textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>{tx.quantity}</td>
                    <td style={{ textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>₹{tx.price?.toLocaleString('en-IN', { minimumFractionDigits: 2 })}</td>
                    <td style={{ textAlign: 'right', fontWeight: 500, fontVariantNumeric: 'tabular-nums' }}>₹{tx.total_amount?.toLocaleString('en-IN', { minimumFractionDigits: 2 })}</td>
                    <td style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-tertiary)', maxWidth: 150, overflow: 'hidden', textOverflow: 'ellipsis' }}>{tx.notes || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <TransactionModal isOpen={modalOpen} onClose={() => setModalOpen(false)} />
    </div>
  )
}
