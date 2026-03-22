import {
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts'

import useAeroStore from '../store/useAeroStore'
import { LAND_FEATURE_COLOURS } from '../constants/landFeatures'

const CLASS_COLOURS = LAND_FEATURE_COLOURS

const CustomTooltip = ({ active, payload }) => {
  if (!active || !payload?.length) return null
  const { name, value } = payload[0]
  return (
    <div style={styles.tooltip}>
      <span style={{ color: CLASS_COLOURS[name] || '#fff', fontWeight: 600 }}>{name}</span>
      <span style={{ color: '#fff', marginLeft: '8px' }}>{value?.toFixed(2)}%</span>
    </div>
  )
}

const renderCustomLabel = ({ cx, cy, midAngle, innerRadius, outerRadius, percent }) => {
  if (percent < 0.04) return null
  const RADIAN = Math.PI / 180
  const radius = innerRadius + (outerRadius - innerRadius) * 0.5
  const x = cx + radius * Math.cos(-midAngle * RADIAN)
  const y = cy + radius * Math.sin(-midAngle * RADIAN)
  return (
    <text
      x={x}
      y={y}
      fill="white"
      textAnchor="middle"
      dominantBaseline="central"
      fontSize={11}
      fontWeight={600}
    >
      {(percent * 100).toFixed(1)}%
    </text>
  )
}

export default function ClassificationResults() {
  const { predictions } = useAeroStore()

  if (!predictions) return null

  const chartData = Object.entries(predictions).map(([name, value]) => ({
    name,
    value: parseFloat(Number(value).toFixed(2)),
    fill: CLASS_COLOURS[name] || '#888',
  }))

  const barData = [...chartData].sort((a, b) => b.value - a.value)

  return (
    <section style={styles.section}>
      <div style={styles.sectionHeader}>
        <span style={styles.sectionNumber}>02</span>
        <div>
          <h2 style={styles.sectionTitle}>Land Feature Composition</h2>
          <p style={styles.sectionSub}>AI-detected distribution across 5 DeepGlobe land classes</p>
        </div>
      </div>

      <div style={styles.statsGrid}>
        {chartData.map(({ name, value }) => (
          <div key={name} style={styles.statCard}>
            <div style={{ ...styles.statColour, background: CLASS_COLOURS[name] || '#888' }} />
            <div>
              <div style={styles.statName}>{name}</div>
              <div style={styles.statValue}>{value.toFixed(2)}%</div>
            </div>
          </div>
        ))}
      </div>

      <div style={styles.chartsRow}>
        <div style={styles.chartCard}>
          <h3 style={styles.chartTitle}>Distribution Overview</h3>
          <ResponsiveContainer width="100%" height={280}>
            <PieChart>
              <Pie
                data={chartData}
                cx="50%"
                cy="50%"
                outerRadius={110}
                innerRadius={50}
                dataKey="value"
                nameKey="name"
                labelLine={false}
                label={renderCustomLabel}
              >
                {chartData.map((entry) => (
                  <Cell key={entry.name} fill={entry.fill} stroke="var(--bg-card)" strokeWidth={2} />
                ))}
              </Pie>
              <Tooltip content={<CustomTooltip />} />
              <Legend
                formatter={(value) => (
                  <span style={{ color: 'var(--text-secondary)', fontSize: '12px' }}>{value}</span>
                )}
              />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div style={styles.chartCard}>
          <h3 style={styles.chartTitle}>Class Comparison</h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={barData} margin={{ top: 10, right: 10, left: -20, bottom: 40 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
              <XAxis
                dataKey="name"
                tick={{ fill: 'var(--text-muted)', fontSize: 11 }}
                angle={-35}
                textAnchor="end"
                interval={0}
              />
              <YAxis
                tick={{ fill: 'var(--text-muted)', fontSize: 11 }}
                tickFormatter={(v) => `${v}%`}
              />
              <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(255,255,255,0.04)' }} />
              <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                {barData.map((entry) => (
                  <Cell key={entry.name} fill={entry.fill} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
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
    animation: 'fadeInUp 0.5s ease 0.1s both',
  },
  sectionHeader: {
    display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1.5rem',
  },
  sectionNumber: {
    fontFamily: 'Syne, sans-serif', fontSize: '2.5rem', fontWeight: 800,
    color: 'var(--accent-cyan)', opacity: 0.4, lineHeight: 1,
  },
  sectionTitle: { fontSize: '1.25rem', fontWeight: 700, color: 'var(--text-primary)' },
  sectionSub: { fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: '2px' },
  statsGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fill, minmax(140px, 1fr))',
    gap: '0.75rem',
    marginBottom: '1.5rem',
  },
  statCard: {
    background: 'var(--bg-secondary)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius-md)',
    padding: '0.75rem 1rem',
    display: 'flex',
    alignItems: 'center',
    gap: '0.75rem',
  },
  statColour: {
    width: '10px', height: '36px', borderRadius: '3px', flexShrink: 0,
  },
  statName: { fontSize: '0.78rem', color: 'var(--text-muted)', marginBottom: '2px' },
  statValue: {
    fontSize: '1.1rem', fontWeight: 700, color: 'var(--text-primary)',
    fontFamily: 'Syne, sans-serif',
  },
  chartsRow: {
    display: 'grid',
    gridTemplateColumns: '1fr 1fr',
    gap: '1.5rem',
  },
  chartCard: {
    background: 'var(--bg-secondary)',
    border: '1px solid var(--border)',
    borderRadius: 'var(--radius-md)',
    padding: '1.25rem',
  },
  chartTitle: {
    fontSize: '0.9rem',
    fontWeight: 600,
    color: 'var(--text-secondary)',
    marginBottom: '1rem',
    letterSpacing: '0.05em',
    textTransform: 'uppercase',
    fontFamily: 'Syne, sans-serif',
  },
  tooltip: {
    background: 'var(--bg-card)',
    border: '1px solid var(--border-light)',
    borderRadius: 'var(--radius-sm)',
    padding: '0.5rem 0.75rem',
    fontSize: '0.85rem',
  },
}
