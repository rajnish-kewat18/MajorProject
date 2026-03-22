/**
 * components/ErrorBanner.jsx
 * ---------------------------
 * Global error banner displayed when API calls fail.
 */

import useAeroStore from '../store/useAeroStore'

export default function ErrorBanner() {
  const { error, clearError } = useAeroStore()
  if (!error) return null

  return (
    <div style={styles.banner}>
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none"
           stroke="currentColor" strokeWidth="2" style={{ flexShrink: 0 }}>
        <circle cx="12" cy="12" r="10"/>
        <line x1="12" y1="8" x2="12" y2="12"/>
        <line x1="12" y1="16" x2="12.01" y2="16"/>
      </svg>
      <span style={styles.message}>{error}</span>
      <button style={styles.closeBtn} onClick={clearError}>✕</button>
    </div>
  )
}

const styles = {
  banner: {
    display: 'flex', alignItems: 'flex-start', gap: '0.75rem',
    background: 'rgba(231,76,60,0.1)',
    border: '1px solid rgba(231,76,60,0.3)',
    borderRadius: 'var(--radius-md)',
    padding: '1rem 1.25rem',
    color: '#e74c3c',
    fontSize: '0.9rem',
    lineHeight: 1.5,
    animation: 'fadeInUp 0.3s ease',
  },
  message: { flex: 1 },
  closeBtn: {
    background: 'none', border: 'none',
    color: '#e74c3c', cursor: 'pointer',
    fontSize: '0.85rem', padding: '0',
    flexShrink: 0, opacity: 0.7,
  },
}
