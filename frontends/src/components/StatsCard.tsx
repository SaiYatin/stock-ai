import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { LucideIcon, TrendingUp, TrendingDown } from 'lucide-react'

interface StatsCardProps {
  label: string
  value: number
  prefix?: string
  suffix?: string
  change?: number
  changeSuffix?: string
  icon: LucideIcon
  decimals?: number
  format?: 'currency' | 'number' | 'percentage'
}

function formatValue(value: number, format: string, decimals: number, prefix: string, suffix: string): string {
  let formatted: string
  if (format === 'currency') {
    formatted = `₹${Math.abs(value).toLocaleString('en-IN', { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}`
  } else if (format === 'percentage') {
    formatted = `${value.toFixed(decimals)}%`
  } else {
    formatted = value.toLocaleString('en-IN', { minimumFractionDigits: decimals, maximumFractionDigits: decimals })
  }
  if (value < 0 && format === 'currency') formatted = `-${formatted}`
  return `${prefix}${formatted}${suffix}`
}

export default function StatsCard({
  label, value, prefix = '', suffix = '', change, changeSuffix = '%',
  icon: Icon, decimals = 2, format = 'number',
}: StatsCardProps) {
  const [displayValue, setDisplayValue] = useState(0)

  useEffect(() => {
    const duration = 800
    const start = performance.now()
    const startVal = displayValue
    const animate = (now: number) => {
      const elapsed = now - start
      const progress = Math.min(elapsed / duration, 1)
      const eased = 1 - Math.pow(1 - progress, 3)
      setDisplayValue(startVal + (value - startVal) * eased)
      if (progress < 1) requestAnimationFrame(animate)
    }
    requestAnimationFrame(animate)
  }, [value])

  const isPositive = change !== undefined ? change >= 0 : true

  return (
    <motion.div
      className="glass-card"
      style={{ padding: 'var(--space-6)', position: 'relative', overflow: 'hidden' }}
      whileHover={{ scale: 1.02 }}
      transition={{ type: 'spring', stiffness: 300, damping: 20 }}
    >
      {/* Background gradient accent */}
      <div style={{
        position: 'absolute',
        top: -30,
        right: -30,
        width: 100,
        height: 100,
        borderRadius: '50%',
        background: 'var(--accent-gradient)',
        opacity: 0.06,
        filter: 'blur(20px)',
      }} />

      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: 'var(--space-4)' }}>
        <div style={{
          width: 40,
          height: 40,
          borderRadius: 'var(--radius-md)',
          background: 'var(--bg-card-hover)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}>
          <Icon size={20} style={{ color: 'var(--accent-primary)' }} />
        </div>
        {change !== undefined && (
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: 4,
            padding: '2px 8px',
            borderRadius: 'var(--radius-full)',
            fontSize: 'var(--font-size-xs)',
            fontWeight: 600,
            color: isPositive ? 'var(--color-success)' : 'var(--color-danger)',
            background: isPositive ? 'var(--color-success-bg)' : 'var(--color-danger-bg)',
          }}>
            {isPositive ? <TrendingUp size={12} /> : <TrendingDown size={12} />}
            {change > 0 ? '+' : ''}{change.toFixed(2)}{changeSuffix}
          </div>
        )}
      </div>

      <div style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-tertiary)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 'var(--space-1)' }}>
        {label}
      </div>
      <div style={{ fontSize: 'var(--font-size-2xl)', fontWeight: 700, color: 'var(--text-primary)' }}>
        {formatValue(displayValue, format, decimals, prefix, suffix)}
      </div>
    </motion.div>
  )
}
