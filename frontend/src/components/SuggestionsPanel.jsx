import { useState } from 'react'

import useAeroStore from '../store/useAeroStore'
import { LAND_FEATURE_COLOURS } from '../constants/landFeatures'

const PRIORITY_STYLES = {
  High: { bg: 'rgba(231,76,60,0.15)', border: '#e74c3c', color: '#e74c3c' },
  Medium: { bg: 'rgba(243,156,18,0.15)', border: '#f39c12', color: '#f39c12' },
  Low: { bg: 'rgba(39,174,96,0.15)', border: '#27ae60', color: '#27ae60' },
}

const CLASS_COLOURS = LAND_FEATURE_COLOURS

export default function SuggestionsPanel() {
  const { suggestions, isFetchingSuggestions } = useAeroStore()
  const [expandedRec, setExpandedRec] = useState(null)

  if (isFetchingSuggestions) {
    return (
      <section style={styles.section}>
        <div style={styles.loadingState}>
          <div style={styles.loadingSpinner} />
          <p style={styles.loadingText}>AI is analysing your land data...</p>
          <p style={styles.loadingSubText}>Generating planning suggestions for the detected land classes</p>
        </div>
      </section>
    )
  }

  if (!suggestions) return null

  return (
    <section style={styles.section}>
      <div style={styles.sectionHeader}>
        <span style={styles.sectionNumber}>04</span>
        <div>
          <h2 style={styles.sectionTitle}>AI Planning Suggestions</h2>
          <p style={styles.sectionSub}>Recommendations grounded in the new DeepGlobe land-cover output</p>
        </div>
      </div>

      <div style={styles.grid}>
        <div style={{ ...styles.card, borderTop: '3px solid var(--accent-green)' }}>
          <div style={styles.cardHeader}>
            <span style={{ ...styles.cardIcon, color: 'var(--accent-green)' }}>+</span>
            <h3 style={styles.cardTitle}>Strengths &amp; Opportunities</h3>
          </div>
          <ul style={styles.list}>
            {suggestions.pros?.map((pro, i) => (
              <li key={i} style={styles.listItem}>
                <span style={{ ...styles.bullet, background: 'var(--accent-green)' }} />
                <span>{pro}</span>
              </li>
            ))}
          </ul>
        </div>

        <div style={{ ...styles.card, borderTop: '3px solid var(--accent-red)' }}>
          <div style={styles.cardHeader}>
            <span style={{ ...styles.cardIcon, color: 'var(--accent-red)' }}>!</span>
            <h3 style={styles.cardTitle}>Risks &amp; Challenges</h3>
          </div>
          <ul style={styles.list}>
            {suggestions.cons?.map((con, i) => (
              <li key={i} style={styles.listItem}>
                <span style={{ ...styles.bullet, background: 'var(--accent-red)' }} />
                <span>{con}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div style={{ ...styles.card, marginTop: '1.25rem', borderTop: '3px solid var(--accent-blue)' }}>
        <div style={styles.cardHeader}>
          <span style={{ ...styles.cardIcon, color: 'var(--accent-blue)' }}>i</span>
          <h3 style={styles.cardTitle}>Actionable Recommendations</h3>
          <span style={styles.recCount}>{suggestions.recommendations?.length} items</span>
        </div>

        <div style={styles.recList}>
          {suggestions.recommendations?.map((rec, i) => {
            const p = PRIORITY_STYLES[rec.priority] || PRIORITY_STYLES.Medium
            const isExpanded = expandedRec === i
            return (
              <div
                key={i}
                style={{ ...styles.recItem, ...(isExpanded ? styles.recItemExpanded : {}) }}
                onClick={() => setExpandedRec(isExpanded ? null : i)}
              >
                <div style={styles.recHeader}>
                  <span
                    style={{
                      ...styles.featureBadge,
                      background: `${CLASS_COLOURS[rec.feature] || '#888'}22`,
                      borderColor: CLASS_COLOURS[rec.feature] || '#888',
                      color: CLASS_COLOURS[rec.feature] || '#888',
                    }}
                  >
                    {rec.feature}
                  </span>

                  <span style={styles.recSuggestion}>
                    {isExpanded
                      ? rec.suggestion
                      : rec.suggestion.slice(0, 70) + (rec.suggestion.length > 70 ? '...' : '')}
                  </span>

                  <span
                    style={{
                      ...styles.priorityBadge,
                      background: p.bg,
                      borderColor: p.border,
                      color: p.color,
                    }}
                  >
                    {rec.priority}
                  </span>

                  <span style={{ color: 'var(--text-muted)', fontSize: '0.8rem', marginLeft: '0.5rem' }}>
                    {isExpanded ? '▲' : '▼'}
                  </span>
                </div>
              </div>
            )
          })}
        </div>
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
    animation: 'fadeInUp 0.5s ease 0.3s both',
  },
  loadingState: {
    display: 'flex', flexDirection: 'column',
    alignItems: 'center', justifyContent: 'center',
    padding: '3rem', gap: '1rem',
  },
  loadingSpinner: {
    width: '40px', height: '40px',
    border: '3px solid var(--border)',
    borderTopColor: 'var(--accent-blue)',
    borderRadius: '50%',
    animation: 'spin 1s linear infinite',
  },
  loadingText: { color: 'var(--text-primary)', fontWeight: 500 },
  loadingSubText: { color: 'var(--text-muted)', fontSize: '0.85rem' },
  sectionHeader: {
    display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1.5rem',
  },
  sectionNumber: {
    fontFamily: 'Syne, sans-serif', fontSize: '2.5rem', fontWeight: 800,
    color: 'var(--accent-orange)', opacity: 0.4, lineHeight: 1,
  },
  sectionTitle: { fontSize: '1.25rem', fontWeight: 700, color: 'var(--text-primary)' },
  sectionSub: { fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '2px' },
  grid: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.25rem' },
  card: {
    background: 'var(--bg-secondary)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius-md)',
    padding: '1.25rem',
  },
  cardHeader: {
    display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '1rem',
  },
  cardIcon: { fontSize: '1rem', fontWeight: 700 },
  cardTitle: {
    fontSize: '0.95rem', fontWeight: 600, color: 'var(--text-primary)',
    fontFamily: 'Syne, sans-serif',
  },
  recCount: {
    marginLeft: 'auto', fontSize: '0.75rem',
    color: 'var(--text-muted)',
    background: 'var(--bg-card)',
    border: '1px solid var(--border)',
    padding: '0.2rem 0.6rem',
    borderRadius: '20px',
  },
  list: { listStyle: 'none', display: 'flex', flexDirection: 'column', gap: '0.6rem' },
  listItem: {
    display: 'flex', gap: '0.75rem',
    fontSize: '0.88rem', color: 'var(--text-secondary)', lineHeight: 1.5,
    alignItems: 'flex-start',
  },
  bullet: {
    width: '6px', height: '6px', borderRadius: '50%',
    flexShrink: 0, marginTop: '6px',
  },
  recList: { display: 'flex', flexDirection: 'column', gap: '0.5rem' },
  recItem: {
    background: 'var(--bg-card)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius-sm)',
    padding: '0.75rem 1rem',
    cursor: 'pointer',
    transition: 'all 0.2s',
  },
  recItemExpanded: {
    border: '1px solid var(--border-light)',
    background: 'var(--bg-card-hover)',
  },
  recHeader: {
    display: 'flex', alignItems: 'center', gap: '0.75rem', flexWrap: 'wrap',
  },
  featureBadge: {
    fontSize: '0.75rem', fontWeight: 600,
    padding: '0.2rem 0.6rem', borderRadius: '20px',
    border: '1px solid', flexShrink: 0,
  },
  recSuggestion: {
    flex: 1, fontSize: '0.87rem', color: 'var(--text-secondary)',
    lineHeight: 1.5,
  },
  priorityBadge: {
    fontSize: '0.72rem', fontWeight: 700,
    padding: '0.2rem 0.6rem', borderRadius: '20px',
    border: '1px solid', flexShrink: 0,
    letterSpacing: '0.05em',
  },
}
