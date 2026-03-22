import Navbar from './components/Navbar'
import ImageUpload from './components/ImageUpload'
import ClassificationResults from './components/ClassificationResults'
import AnnotatedImageView from './components/AnnotatedImageView'
import SuggestionsPanel from './components/SuggestionsPanel'
import ReportDownload from './components/ReportDownload'
import ErrorBanner from './components/ErrorBanner'
import useAeroStore from './store/useAeroStore'
import { LAND_FEATURE_LIST } from './constants/landFeatures'

export default function App() {
  const { predictions } = useAeroStore()

  return (
    <div style={styles.app}>
      <Navbar />

      <main style={styles.main}>
        <header style={styles.hero}>
          <div style={styles.heroTag}>AI-Powered Land Segmentation</div>
          <h1 style={styles.heroTitle}>
            Aerial Image
            <span style={styles.heroAccent}> Intelligence</span>
          </h1>
          <p style={styles.heroSub}>
            Upload an aerial image to get DeepGlobe land-cover classification,
            visual annotation, and AI-powered planning insights.
          </p>

          <div style={styles.steps}>
            {[
              { n: '01', label: 'Upload Image' },
              { n: '02', label: 'AI Analysis' },
              { n: '03', label: 'Get Suggestions' },
              { n: '04', label: 'Download Report' },
            ].map((step, i) => (
              <div key={i} style={styles.step}>
                <span style={styles.stepNum}>{step.n}</span>
                <span style={styles.stepLabel}>{step.label}</span>
                {i < 3 && <span style={styles.stepArrow}>→</span>}
              </div>
            ))}
          </div>
        </header>

        <ErrorBanner />

        <div style={styles.contentGrid}>
          <div style={styles.leftCol}>
            <ImageUpload />
          </div>

          <div style={styles.rightCol}>
            {predictions && (
              <>
                <ClassificationResults />
                <AnnotatedImageView />
                <SuggestionsPanel />
                <ReportDownload />
              </>
            )}

            {!predictions && (
              <div style={styles.emptyState}>
                <div style={styles.emptyIcon}>
                  <svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="var(--border-light)" strokeWidth="1">
                    <circle cx="12" cy="12" r="10" />
                    <circle cx="12" cy="12" r="3" />
                    <line x1="12" y1="2" x2="12" y2="5" />
                    <line x1="12" y1="19" x2="12" y2="22" />
                    <line x1="2" y1="12" x2="5" y2="12" />
                    <line x1="19" y1="12" x2="22" y2="12" />
                  </svg>
                </div>
                <h3 style={styles.emptyTitle}>Awaiting Analysis</h3>
                <p style={styles.emptyText}>
                  Upload an aerial image and click "Analyse Image"
                  to see Building, Land, Vegetation, Water, and Road results here.
                </p>
                <div style={styles.featureList}>
                  {LAND_FEATURE_LIST.map(({ colour, label }) => (
                    <div key={label} style={styles.featureChip}>
                      <span style={{ ...styles.featureDot, background: colour }} />
                      {label}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </main>

      <footer style={styles.footer}>
        <span>AeroVision - Aerial Intelligence Platform</span>
        <span style={{ color: 'var(--text-muted)' }}>
          Major Project · {new Date().getFullYear()}
        </span>
      </footer>
    </div>
  )
}

const styles = {
  app: {
    minHeight: '100vh',
    display: 'flex',
    flexDirection: 'column',
    position: 'relative',
    zIndex: 1,
  },
  main: {
    flex: 1,
    maxWidth: '1280px',
    margin: '0 auto',
    width: '100%',
    padding: '2rem',
    display: 'flex',
    flexDirection: 'column',
    gap: '2rem',
  },
  hero: {
    textAlign: 'center',
    padding: '2rem 0 1rem',
  },
  heroTag: {
    display: 'inline-block',
    fontSize: '0.75rem',
    fontWeight: 600,
    letterSpacing: '0.12em',
    textTransform: 'uppercase',
    color: 'var(--accent-cyan)',
    background: 'rgba(0,212,255,0.08)',
    border: '1px solid rgba(0,212,255,0.2)',
    padding: '0.35rem 1rem',
    borderRadius: '20px',
    marginBottom: '1.25rem',
  },
  heroTitle: {
    fontFamily: 'Syne, sans-serif',
    fontSize: 'clamp(2rem, 5vw, 3.5rem)',
    fontWeight: 800,
    color: 'var(--text-primary)',
    lineHeight: 1.1,
    marginBottom: '1rem',
    letterSpacing: '-0.03em',
  },
  heroAccent: {
    background: 'linear-gradient(135deg, var(--accent-cyan), var(--accent-blue))',
    WebkitBackgroundClip: 'text',
    WebkitTextFillColor: 'transparent',
    backgroundClip: 'text',
  },
  heroSub: {
    fontSize: '1rem',
    color: 'var(--text-secondary)',
    maxWidth: '540px',
    margin: '0 auto 2rem',
    lineHeight: 1.7,
  },
  steps: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '0.5rem',
    flexWrap: 'wrap',
  },
  step: {
    display: 'flex', alignItems: 'center', gap: '0.5rem',
  },
  stepNum: {
    fontFamily: 'Syne, sans-serif',
    fontSize: '0.7rem', fontWeight: 800,
    color: 'var(--accent-blue)',
    background: 'rgba(41,128,185,0.1)',
    border: '1px solid rgba(41,128,185,0.3)',
    width: '28px', height: '28px',
    borderRadius: '50%',
    display: 'flex', alignItems: 'center', justifyContent: 'center',
  },
  stepLabel: {
    fontSize: '0.82rem', color: 'var(--text-secondary)',
  },
  stepArrow: {
    color: 'var(--border-light)', marginLeft: '0.5rem',
    fontSize: '0.8rem',
  },
  contentGrid: {
    display: 'grid',
    gridTemplateColumns: '380px 1fr',
    gap: '2rem',
    alignItems: 'start',
  },
  leftCol: {
    position: 'sticky',
    top: '80px',
  },
  rightCol: {
    display: 'flex',
    flexDirection: 'column',
    gap: '1.5rem',
  },
  emptyState: {
    background: 'var(--bg-card)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius-lg)',
    padding: '3rem 2rem',
    textAlign: 'center',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    gap: '1rem',
  },
  emptyIcon: { opacity: 0.4, marginBottom: '0.5rem' },
  emptyTitle: {
    fontFamily: 'Syne, sans-serif',
    fontSize: '1.25rem', fontWeight: 700,
    color: 'var(--text-secondary)',
  },
  emptyText: {
    fontSize: '0.9rem', color: 'var(--text-muted)',
    maxWidth: '340px', lineHeight: 1.6,
  },
  featureList: {
    display: 'flex', flexWrap: 'wrap',
    gap: '0.5rem', justifyContent: 'center',
    marginTop: '0.5rem',
  },
  featureChip: {
    display: 'flex', alignItems: 'center', gap: '0.4rem',
    fontSize: '0.78rem', color: 'var(--text-muted)',
    background: 'var(--bg-secondary)',
    border: '1px solid var(--border)',
    padding: '0.3rem 0.7rem',
    borderRadius: '20px',
  },
  featureDot: {
    width: '8px', height: '8px', borderRadius: '50%', flexShrink: 0,
  },
  footer: {
    borderTop: '1px solid var(--border)',
    padding: '1.25rem 2rem',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    fontSize: '0.8rem',
    color: 'var(--text-muted)',
    maxWidth: '1280px',
    margin: '0 auto',
    width: '100%',
  },
}
