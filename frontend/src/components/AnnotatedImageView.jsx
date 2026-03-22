/**
 * components/AnnotatedImageView.jsx
 * ----------------------------------
 * AeroVision M-04 — Section 3: Annotated Image View
 * Shows original vs annotated image side by side.
 */

import { useState } from 'react'
import useAeroStore from '../store/useAeroStore'

export default function AnnotatedImageView() {
  const { uploadedImageUrl, annotatedImageUrl } = useAeroStore()
  const [activeTab, setActiveTab] = useState('comparison')

  if (!annotatedImageUrl) return null

  return (
    <section style={styles.section}>
      <div style={styles.sectionHeader}>
        <span style={styles.sectionNumber}>03</span>
        <div>
          <h2 style={styles.sectionTitle}>Image Analysis View</h2>
          <p style={styles.sectionSub}>Original vs AI-annotated aerial image</p>
        </div>
      </div>

      {/* Tab switcher */}
      <div style={styles.tabs}>
        {['comparison', 'original', 'annotated'].map((tab) => (
          <button
            key={tab}
            style={{ ...styles.tab, ...(activeTab === tab ? styles.tabActive : {}) }}
            onClick={() => setActiveTab(tab)}
          >
            {tab.charAt(0).toUpperCase() + tab.slice(1)}
          </button>
        ))}
      </div>

      {/* Image display */}
      <div style={styles.imageContainer}>
        {activeTab === 'comparison' && (
          <div style={styles.comparisonGrid}>
            <div style={styles.imageWrapper}>
              <div style={styles.imageLabel}>
                <span style={styles.labelDot} />
                Original Image
              </div>
              <img src={uploadedImageUrl} alt="Original" style={styles.image} />
            </div>
            <div style={styles.divider} />
            <div style={styles.imageWrapper}>
              <div style={styles.imageLabel}>
                <span style={{ ...styles.labelDot, background: 'var(--accent-cyan)' }} />
                AI Annotated
              </div>
              <img
                src={annotatedImageUrl}
                alt="Annotated"
                style={styles.image}
                onError={(e) => { e.target.style.display = 'none' }}
              />
            </div>
          </div>
        )}

        {activeTab === 'original' && (
          <img src={uploadedImageUrl} alt="Original" style={styles.singleImage} />
        )}

        {activeTab === 'annotated' && (
          <img
            src={annotatedImageUrl}
            alt="Annotated"
            style={styles.singleImage}
            onError={(e) => {
              e.target.style.display = 'none'
              e.target.parentElement.innerHTML = '<p style="color:var(--text-muted);text-align:center;padding:2rem">Annotated image loading... Please wait for the API to finish processing.</p>'
            }}
          />
        )}
      </div>
    </section>
  )
}

const styles = {
  section: {
    background: 'var(--bg-card)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius-lg)',
    padding: '2rem',
    boxShadow: 'var(--shadow-card)',
    animation: 'fadeInUp 0.5s ease 0.2s both',
  },
  sectionHeader: {
    display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1.5rem',
  },
  sectionNumber: {
    fontFamily: 'Syne, sans-serif', fontSize: '2.5rem', fontWeight: 800,
    color: 'var(--accent-green)', opacity: 0.4, lineHeight: 1,
  },
  sectionTitle: { fontSize: '1.25rem', fontWeight: 700, color: 'var(--text-primary)' },
  sectionSub: { fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '2px' },
  tabs: {
    display: 'flex', gap: '0.5rem', marginBottom: '1.25rem',
  },
  tab: {
    padding: '0.45rem 1rem',
    background: 'var(--bg-secondary)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius-sm)',
    color: 'var(--text-muted)',
    fontSize: '0.85rem',
    cursor: 'pointer',
    transition: 'all 0.2s',
    fontFamily: 'DM Sans, sans-serif',
  },
  tabActive: {
    background: 'rgba(41,128,185,0.15)',
    border: '1px solid var(--accent-blue)',
    color: 'var(--accent-blue)',
  },
  imageContainer: {
    borderRadius: 'var(--radius-md)',
    overflow: 'hidden',
    background: 'var(--bg-secondary)',
    border: '1px solid var(--border)',
  },
  comparisonGrid: {
    display: 'grid', gridTemplateColumns: '1fr 1px 1fr',
  },
  imageWrapper: { position: 'relative' },
  imageLabel: {
    position: 'absolute', top: '0.75rem', left: '0.75rem',
    background: 'rgba(8,12,20,0.85)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius-sm)',
    padding: '0.3rem 0.7rem',
    fontSize: '0.78rem',
    color: 'var(--text-secondary)',
    display: 'flex', alignItems: 'center', gap: '0.4rem',
    zIndex: 2, backdropFilter: 'blur(4px)',
  },
  labelDot: {
    width: '7px', height: '7px', borderRadius: '50%',
    background: 'var(--accent-blue)', flexShrink: 0,
  },
  image: {
    width: '100%', maxHeight: '380px',
    objectFit: 'contain', display: 'block',
    background: 'rgba(7, 12, 21, 0.92)',
    padding: '0.5rem',
  },
  divider: { background: 'var(--border)', width: '1px' },
  singleImage: {
    width: '100%', maxHeight: '460px',
    objectFit: 'contain', display: 'block',
    padding: '1rem',
    background: 'rgba(7, 12, 21, 0.92)',
  },
}
