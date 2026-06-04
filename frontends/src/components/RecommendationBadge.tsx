const SIGNAL_STYLES: Record<string, { bg: string; color: string; label: string }> = {
  STRONG_BUY: { bg: 'rgba(16, 185, 129, 0.2)', color: '#10b981', label: 'Strong Buy' },
  BUY: { bg: 'rgba(16, 185, 129, 0.12)', color: '#34d399', label: 'Buy' },
  HOLD: { bg: 'rgba(245, 158, 11, 0.12)', color: '#f59e0b', label: 'Hold' },
  SELL: { bg: 'rgba(239, 68, 68, 0.12)', color: '#f87171', label: 'Sell' },
  STRONG_SELL: { bg: 'rgba(239, 68, 68, 0.2)', color: '#ef4444', label: 'Strong Sell' },
}

interface RecommendationBadgeProps {
  signal: string
  size?: 'sm' | 'md' | 'lg'
}

export default function RecommendationBadge({ signal, size = 'md' }: RecommendationBadgeProps) {
  const style = SIGNAL_STYLES[signal] || SIGNAL_STYLES.HOLD
  const fontSize = size === 'sm' ? 'var(--font-size-xs)' : size === 'lg' ? 'var(--font-size-sm)' : 'var(--font-size-xs)'
  const padding = size === 'sm' ? '1px 6px' : size === 'lg' ? '4px 14px' : '2px 10px'

  return (
    <span style={{
      display: 'inline-flex',
      alignItems: 'center',
      padding,
      borderRadius: 'var(--radius-full)',
      fontSize,
      fontWeight: 700,
      letterSpacing: '0.02em',
      color: style.color,
      background: style.bg,
      border: `1px solid ${style.color}33`,
      whiteSpace: 'nowrap',
    }}>
      {style.label}
    </span>
  )
}
