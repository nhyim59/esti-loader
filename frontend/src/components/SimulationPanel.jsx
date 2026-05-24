import React, { useState } from 'react'
import { engineApi } from '../services/api'
import { Line } from 'react-chartjs-2'
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend } from 'chart.js'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend)

const S = {
  wrap: { background: '#fff', borderRadius: 12, padding: 24, boxShadow: '0 2px 8px rgba(0,0,0,0.06)' },
  header: { fontSize: 16, fontWeight: 700, color: '#1a5276', marginBottom: 20 },
  sliderRow: { marginBottom: 18 },
  sliderLabel: { display: 'flex', justifyContent: 'space-between', fontSize: 14, fontWeight: 600, color: '#444', marginBottom: 6 },
  slider: { width: '100%', accentColor: '#1a5276' },
  result: { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 14, marginTop: 24 },
  card: { background: '#eaf4fb', borderRadius: 10, padding: '14px 18px' },
  cardLabel: { fontSize: 12, color: '#888' },
  cardValue: { fontSize: 20, fontWeight: 700, color: '#1a5276', marginTop: 2 },
  runBtn: { background: '#1a5276', color: '#fff', border: 'none', padding: '10px 24px', borderRadius: 8, fontWeight: 700, fontSize: 14, cursor: 'pointer', marginTop: 16 },
  history: { marginTop: 32 },
  histTitle: { fontSize: 14, fontWeight: 700, color: '#555', marginBottom: 12 },
}

export default function SimulationPanel({ projectId, project }) {
  const [vars, setVars] = useState({ bid_price_multiplier: 1.0, labor_rate_multiplier: 1.0, material_rate_multiplier: 1.0 })
  const [result, setResult] = useState(null)
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(false)

  const run = async () => {
    setLoading(true)
    try {
      const res = await engineApi.simulate(projectId, vars)
      setResult(res.data)
      setHistory(prev => [...prev, { ...res.data, vars: { ...vars } }].slice(-10))
    } catch (err) {
      alert(err.response?.data?.detail || '시뮬레이션 실패. 단가 데이터를 먼저 생성해주세요.')
    } finally {
      setLoading(false)
    }
  }

  const pct = (v) => `${((v - 1) * 100).toFixed(0)}%`

  const chartData = history.length > 1 ? {
    labels: history.map((_, i) => `시나리오 ${i + 1}`),
    datasets: [
      { label: '이익률(%)', data: history.map(h => h.margin_rate), borderColor: '#27ae60', tension: 0.3 },
    ],
  } : null

  return (
    <div style={S.wrap}>
      <div style={S.header}>💹 시나리오 기반 수익성 시뮬레이션</div>

      <div style={{ maxWidth: 600 }}>
        {[
          { key: 'bid_price_multiplier', label: '낙찰가 조정', min: 0.8, max: 1.3, step: 0.01 },
          { key: 'labor_rate_multiplier', label: '노무비 조정', min: 0.8, max: 1.5, step: 0.01 },
          { key: 'material_rate_multiplier', label: '자재비 조정', min: 0.8, max: 1.5, step: 0.01 },
        ].map(({ key, label, min, max, step }) => (
          <div key={key} style={S.sliderRow}>
            <div style={S.sliderLabel}>
              <span>{label}</span>
              <span style={{ color: vars[key] > 1 ? '#e74c3c' : '#27ae60' }}>
                {pct(vars[key])} ({vars[key].toFixed(2)}x)
              </span>
            </div>
            <input
              type="range" min={min} max={max} step={step}
              value={vars[key]}
              style={S.slider}
              onChange={e => setVars({ ...vars, [key]: parseFloat(e.target.value) })}
            />
          </div>
        ))}
      </div>

      <button style={S.runBtn} onClick={run} disabled={loading}>
        {loading ? '계산 중...' : '▶ 시뮬레이션 실행'}
      </button>

      {result && (
        <div style={S.result}>
          <div style={S.card}>
            <div style={S.cardLabel}>낙찰가(입찰금액)</div>
            <div style={S.cardValue}>{(result.bid_price / 1e8).toFixed(1)}억</div>
          </div>
          <div style={S.card}>
            <div style={S.cardLabel}>총 공사비</div>
            <div style={S.cardValue}>{(result.total_cost / 1e8).toFixed(1)}억</div>
          </div>
          <div style={S.card}>
            <div style={S.cardLabel}>예상 이익</div>
            <div style={{ ...S.cardValue, color: result.margin > 0 ? '#27ae60' : '#e74c3c' }}>
              {(result.margin / 1e8).toFixed(2)}억
            </div>
          </div>
          <div style={S.card}>
            <div style={S.cardLabel}>이익률</div>
            <div style={{ ...S.cardValue, color: result.margin_rate > 3 ? '#27ae60' : result.margin_rate > 0 ? '#e67e22' : '#e74c3c' }}>
              {result.margin_rate.toFixed(2)}%
            </div>
          </div>
          <div style={S.card}>
            <div style={S.cardLabel}>세대당 원가</div>
            <div style={S.cardValue}>{Math.round(result.cost_per_household / 10000).toLocaleString()}만원</div>
          </div>
        </div>
      )}

      {chartData && (
        <div style={S.history}>
          <div style={S.histTitle}>시나리오별 이익률 추이</div>
          <div style={{ maxWidth: 600 }}>
            <Line data={chartData} options={{
              plugins: { legend: { display: true } },
              scales: { y: { title: { display: true, text: '이익률 (%)' } } },
            }} />
          </div>
        </div>
      )}
    </div>
  )
}
