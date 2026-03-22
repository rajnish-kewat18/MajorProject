/**
 * components/Navbar.jsx
 * ----------------------
 * AeroVision M-04 — Top Navigation Bar
 */

import { useState, useEffect } from 'react'
import { checkHealth } from '../services/api'

export default function Navbar() {
  const [apiStatus, setApiStatus] = useState('checking') // 'checking' | 'online' | 'offline'

  useEffect(() => {
    const check = async () => {
      try {
        await checkHealth()
        setApiStatus('online')
      } catch {
        setApiStatus('offline')
      }
    }
    check()
    const interval = setInterval(check, 30000) // re-check every 30s
    return () => clearInterval(interval)
  }, [])

  return (
    <nav style={styles.nav}>
      <div style={styles.inner}>
        {/* Logo */}
        <div style={styles.logo}>
          <div style={styles.logoIcon}>
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none"
                 stroke="var(--accent-cyan)" strokeWidth="2">
              <circle cx="12" cy="12" r="10"/>
              <circle cx="12" cy="12" r="3"/>
              <line x1="12" y1="2" x2="12" y2="5"/>
              <line x1="12" y1="19" x2="12" y2="22"/>
              <line x1="2" y1="12" x2="5" y2="12"/>
              <line x1="19" y1="12" x2="22" y2="12"/>
            </svg>
          </div>
          <div>
            <span style={styles.logoText}>AEROVISION</span>
            <span style={styles.logoTagline}>Aerial Intelligence Platform</span>
          </div>
        </div>

        {/* Right side */}
        <div style={styles.right}>
          <div style={styles.statusPill}>
            <span style={{
              ...styles.statusDot,
              background: apiStatus === 'online'   ? 'var(--accent-green)'
                        : apiStatus === 'offline'  ? 'var(--accent-red)'
                        : 'var(--accent-yellow)',
              animation: apiStatus === 'checking' ? 'pulse-glow 1.5s infinite' : 'none',
            }} />
            <span style={styles.statusText}>
              API {apiStatus === 'online'   ? 'Online'
                 : apiStatus === 'offline'  ? 'Offline'
                 : 'Checking...'}
            </span>
          </div>

          <div style={styles.versionTag}>v1.0</div>
        </div>
      </div>
    </nav>
  )
}

const styles = {
  nav: {
    position: 'sticky', top: 0, zIndex: 100,
    background: 'rgba(8,12,20,0.92)',
    borderBottom: '1px solid var(--border)',
    backdropFilter: 'blur(12px)',
  },
  inner: {
    maxWidth: '1280px', margin: '0 auto',
    padding: '0.9rem 2rem',
    display: 'flex', alignItems: 'center', justifyContent: 'space-between',
  },
  logo: { display: 'flex', alignItems: 'center', gap: '0.85rem' },
  logoIcon: {
    width: '40px', height: '40px',
    background: 'rgba(0,212,255,0.08)',
    border: '1px solid rgba(0,212,255,0.2)',
    borderRadius: 'var(--radius-md)',
    display: 'flex', alignItems: 'center', justifyContent: 'center',
  },
  logoText: {
    display: 'block',
    fontFamily: 'Syne, sans-serif',
    fontSize: '1.1rem', fontWeight: 800,
    letterSpacing: '0.1em',
    color: 'var(--text-primary)',
  },
  logoTagline: {
    display: 'block',
    fontSize: '0.7rem', color: 'var(--text-muted)',
    letterSpacing: '0.05em',
  },
  right: { display: 'flex', alignItems: 'center', gap: '0.75rem' },
  statusPill: {
    display: 'flex', alignItems: 'center', gap: '0.5rem',
    background: 'var(--bg-card)',
    border: '1px solid var(--border)',
    padding: '0.35rem 0.85rem',
    borderRadius: '20px',
  },
  statusDot: {
    width: '7px', height: '7px', borderRadius: '50%', flexShrink: 0,
  },
  statusText: { fontSize: '0.78rem', color: 'var(--text-secondary)' },
  versionTag: {
    fontSize: '0.72rem', color: 'var(--text-muted)',
    background: 'var(--bg-card)',
    border: '1px solid var(--border)',
    padding: '0.3rem 0.65rem',
    borderRadius: '20px',
    fontFamily: 'Syne, sans-serif',
  },
}
