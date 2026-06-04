import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { X, ArrowUpCircle, ArrowDownCircle } from 'lucide-react'
import { useAddTransaction, useStocks } from '../hooks/useApi'

interface TransactionModalProps {
  isOpen: boolean
  onClose: () => void
  preselectedStockId?: string
}

export default function TransactionModal({ isOpen, onClose, preselectedStockId }: TransactionModalProps) {
  const { data: stocksData } = useStocks()
  const addTransaction = useAddTransaction()

  const [type, setType] = useState<'BUY' | 'SELL'>('BUY')
  const [stockId, setStockId] = useState(preselectedStockId || '')
  const [quantity, setQuantity] = useState('')
  const [price, setPrice] = useState('')
  const [fees, setFees] = useState('')
  const [date, setDate] = useState(new Date().toISOString().slice(0, 16))
  const [notes, setNotes] = useState('')
  const [error, setError] = useState('')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')

    if (!stockId || !quantity || !price) {
      setError('Please fill in all required fields')
      return
    }

    try {
      await addTransaction.mutateAsync({
        stock_id: stockId,
        type,
        quantity: parseFloat(quantity),
        price: parseFloat(price),
        fees: fees ? parseFloat(fees) : 0,
        transacted_at: new Date(date).toISOString(),
        notes: notes || undefined,
      })
      onClose()
      // Reset form
      setType('BUY')
      setStockId(preselectedStockId || '')
      setQuantity('')
      setPrice('')
      setFees('')
      setNotes('')
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Failed to add transaction')
    }
  }

  const stocks = stocksData?.stocks || []

  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div
          className="modal-overlay"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          onClick={onClose}
        >
          <motion.div
            className="modal-content"
            initial={{ opacity: 0, scale: 0.95, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: 20 }}
            transition={{ type: 'spring', damping: 25, stiffness: 300 }}
            onClick={e => e.stopPropagation()}
          >
            {/* Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-6)' }}>
              <h2 style={{ fontSize: 'var(--font-size-xl)', fontWeight: 700 }}>Add Transaction</h2>
              <button onClick={onClose} className="btn btn-ghost" style={{ padding: 4 }}>
                <X size={20} />
              </button>
            </div>

            {/* Type Toggle */}
            <div style={{ display: 'flex', gap: 'var(--space-2)', marginBottom: 'var(--space-6)' }}>
              <button
                onClick={() => setType('BUY')}
                className="btn"
                style={{
                  flex: 1,
                  padding: 'var(--space-3)',
                  background: type === 'BUY' ? 'var(--color-success-bg)' : 'var(--bg-input)',
                  color: type === 'BUY' ? 'var(--color-success)' : 'var(--text-secondary)',
                  border: type === 'BUY' ? '1px solid rgba(16,185,129,0.3)' : '1px solid var(--border-subtle)',
                  fontWeight: 600,
                }}
              >
                <ArrowUpCircle size={18} /> Buy
              </button>
              <button
                onClick={() => setType('SELL')}
                className="btn"
                style={{
                  flex: 1,
                  padding: 'var(--space-3)',
                  background: type === 'SELL' ? 'var(--color-danger-bg)' : 'var(--bg-input)',
                  color: type === 'SELL' ? 'var(--color-danger)' : 'var(--text-secondary)',
                  border: type === 'SELL' ? '1px solid rgba(239,68,68,0.3)' : '1px solid var(--border-subtle)',
                  fontWeight: 600,
                }}
              >
                <ArrowDownCircle size={18} /> Sell
              </button>
            </div>

            <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
              {/* Stock Select */}
              <div>
                <label className="label">Stock *</label>
                <select className="select" value={stockId} onChange={e => setStockId(e.target.value)} required>
                  <option value="">Select a stock...</option>
                  {stocks.map((s: any) => (
                    <option key={s.id} value={s.id}>{s.ticker} — {s.name}</option>
                  ))}
                </select>
              </div>

              {/* Quantity & Price */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-4)' }}>
                <div>
                  <label className="label">Quantity *</label>
                  <input className="input" type="number" step="any" min="0.0001" placeholder="100"
                    value={quantity} onChange={e => setQuantity(e.target.value)} required />
                </div>
                <div>
                  <label className="label">Price (₹) *</label>
                  <input className="input" type="number" step="any" min="0.01" placeholder="1500.00"
                    value={price} onChange={e => setPrice(e.target.value)} required />
                </div>
              </div>

              {/* Date & Fees */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-4)' }}>
                <div>
                  <label className="label">Date & Time *</label>
                  <input className="input" type="datetime-local" value={date} onChange={e => setDate(e.target.value)} required />
                </div>
                <div>
                  <label className="label">Fees (₹)</label>
                  <input className="input" type="number" step="any" min="0" placeholder="0"
                    value={fees} onChange={e => setFees(e.target.value)} />
                </div>
              </div>

              {/* Notes */}
              <div>
                <label className="label">Notes</label>
                <input className="input" type="text" placeholder="Optional notes..."
                  value={notes} onChange={e => setNotes(e.target.value)} />
              </div>

              {/* Total */}
              {quantity && price && (
                <div style={{
                  padding: 'var(--space-3) var(--space-4)',
                  background: 'var(--bg-card)',
                  borderRadius: 'var(--radius-md)',
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                }}>
                  <span style={{ color: 'var(--text-secondary)', fontSize: 'var(--font-size-sm)' }}>
                    Total Amount
                  </span>
                  <span style={{ fontWeight: 700, fontSize: 'var(--font-size-lg)' }}>
                    ₹{(parseFloat(quantity) * parseFloat(price)).toLocaleString('en-IN', { minimumFractionDigits: 2 })}
                  </span>
                </div>
              )}

              {/* Error */}
              {error && (
                <div style={{ color: 'var(--color-danger)', fontSize: 'var(--font-size-sm)', padding: 'var(--space-2)' }}>
                  {error}
                </div>
              )}

              {/* Submit */}
              <button
                type="submit"
                className="btn btn-primary btn-lg"
                disabled={addTransaction.isPending}
                style={{ width: '100%', marginTop: 'var(--space-2)' }}
              >
                {addTransaction.isPending ? 'Processing...' : `Record ${type}`}
              </button>
            </form>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}
