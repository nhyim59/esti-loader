import React, { useState, useEffect } from 'react'
import { engineApi } from '../services/api'
import { Bar } from 'react-chartjs-2'
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Tooltip, Legend } from 'chart.js'

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend)

const S = {
  wrap: { background: '#fff', borderRadius: 12, padding: 24, boxShadow: '0 2px 8px rgba(0,0,0,0.06)' },
  header: { fontSize: 16, fontWeight: 700, color: '#1a5276', marginBottom: 16 },
  empty: { textAlign: 'center', color: '#27ae60', padding: '40px 0', fontSize: 15 },
  card: { border: '1px solid #ffcdd2', background: '#fff8f8', borderRadius: 10, padding: '14px 18px', marginBottom: 12 },
  cardHeader: { display: 'flex', justifyContent: 'space-between', alignItems: 'center' },
  cardTitle: { fontWeight: 700, color: '#c0392b' },
  deviation: { fontWeight: 700, fontSize: 15 },
  meta: { fontSize: 13, color: '#888', marginTop: 6 },
  chartWrap: { marginTop: 24, maxWidth: 700 },
}

export default function AnomalyPanel({ projectId, costs }) {
  const [anomalies, setAnomalies] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    engineApi.anomalies(projectId).then(r => setAnomalies(r.data)).finally(() => setLoading(false))
  }, [projectId])

  if (loading) return <div style={S.wrap}>분석 중...</div>

  if (anomalies.length === 0) return (
    <div style={S.wrap}>
      <div style={S.empty}>
        ✅ 모든 공종이 정상 범위 내에 있습니다.<br />
        <span style={{ fontSize: 13, color: '#aaa' }}>과거 평균 대비 ±15% 이내</span>
      </div>
    </div>
  )

  const chartData = {
    labels: anomalies.slice(0, 15).map(a => a.item_name || a.std_code),
    datasets: [{
      label: '편차 (%)',
      data: anomalies.slice(0, 15).map(a => a.anomaly_deviation),
      backgroundColor: anomalies.slice(0, 15).map(a => (a.anomaly_deviation > 0 ? '#e74c3c' : '#3498db')),
    }],
  }

  return (
    <div style={S.wrap}>
      <div style={S.header}>⚠️ 이상치 공종 ({anomalies.length}건) — 과거 평균 대비 ±15% 초과</div>
      {anomalies.map(a => (
        <div key={a.id} style={S.card}>
          <div style={S.cardHeader}>
            <span style={S.cardTitle}>{a.item_name}</span>
            <span style={{ ...S.deviation, color: a.anomaly_deviation > 0 ? '#e74c3c' : '#2980b9' }}>
              {a.anomaly_deviation > 0 ? '+' : ''}{a.anomaly_deviation?.toFixed(1)}%
            </span>
          </div>
          <div style={S.meta}>
            {a.std_code} | {a.category} | 단가: {a.unit_price ? Math.round(a.unit_price).toLocaleString() : '-'}원
          </div>
          {a.source_refs?.length > 0 && (
            <div style={{ marginTop: 6, fontSize: 12, color: '#888' }}>
              참조: {a.source_refs.map(r => r.project_title).join(', ')}
            </div>
          )}
        </div>
      ))}
      <div style={S.chartWrap}>
        <Bar data={chartData} options={{
          plugins: { legend: { display: false } },
          scales: { y: { title: { display: true, text: '편차 (%)' } } },
          indexAxis: 'y',
        }} />
      </div>
    </div>
  )
}
