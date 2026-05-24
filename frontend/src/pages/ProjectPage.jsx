import React, { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { projectApi, engineApi } from '../services/api'
import CostTable from '../components/CostTable'
import AnomalyPanel from '../components/AnomalyPanel'
import SimulationPanel from '../components/SimulationPanel'

const TABS = [
  { key: 'cost', label: 'S-002 AI 단가 산정' },
  { key: 'anomaly', label: 'S-003 이상치 검토' },
  { key: 'simulation', label: 'S-004 수익성 시뮬레이션' },
]

const S = {
  page: { minHeight: '100vh', background: '#f0f4f8' },
  nav: { background: '#1a5276', color: '#fff', padding: '16px 32px', display: 'flex', alignItems: 'center', gap: 16 },
  back: { background: 'none', border: 'none', color: '#fff', cursor: 'pointer', fontSize: 18 },
  navTitle: { fontSize: 18, fontWeight: 700 },
  content: { maxWidth: 1200, margin: '0 auto', padding: '24px' },
  info: { background: '#fff', borderRadius: 12, padding: '20px 24px', marginBottom: 20, display: 'flex', gap: 32, flexWrap: 'wrap', boxShadow: '0 2px 8px rgba(0,0,0,0.06)' },
  infoItem: { display: 'flex', flexDirection: 'column' },
  infoLabel: { fontSize: 12, color: '#888' },
  infoValue: { fontSize: 16, fontWeight: 700, color: '#1a5276' },
  tabRow: { display: 'flex', gap: 4, marginBottom: 20 },
  tab: { padding: '10px 20px', border: 'none', borderRadius: '8px 8px 0 0', cursor: 'pointer', fontWeight: 600, fontSize: 14 },
  engineBtn: { marginLeft: 'auto', background: '#27ae60', color: '#fff', border: 'none', padding: '10px 22px', borderRadius: 8, fontWeight: 700, fontSize: 14, cursor: 'pointer' },
}

export default function ProjectPage({ user }) {
  const { id } = useParams()
  const navigate = useNavigate()
  const [project, setProject] = useState(null)
  const [costs, setCosts] = useState([])
  const [tab, setTab] = useState('cost')
  const [engineLoading, setEngineLoading] = useState(false)
  const [engineResult, setEngineResult] = useState(null)

  const loadProject = async () => {
    const [pRes, cRes] = await Promise.all([projectApi.get(id), projectApi.getCosts(id)])
    setProject(pRes.data)
    setCosts(cRes.data)
  }

  useEffect(() => { loadProject() }, [id])

  const runEngine = async () => {
    setEngineLoading(true)
    try {
      const res = await engineApi.run(id)
      setEngineResult(res.data)
      await loadProject()
    } catch (err) {
      alert(err.response?.data?.detail || 'AI 엔진 실행 실패')
    } finally {
      setEngineLoading(false)
    }
  }

  if (!project) return <div style={{ padding: 40, color: '#1a5276' }}>로딩 중...</div>

  return (
    <div style={S.page}>
      <nav style={S.nav}>
        <button style={S.back} onClick={() => navigate('/')}>←</button>
        <span style={S.navTitle}>{project.title}</span>
      </nav>

      <div style={S.content}>
        <div style={S.info}>
          <div style={S.infoItem}><span style={S.infoLabel}>위치</span><span style={S.infoValue}>{project.location}</span></div>
          <div style={S.infoItem}><span style={S.infoLabel}>연면적</span><span style={S.infoValue}>{project.total_gfa.toLocaleString()}㎡</span></div>
          <div style={S.infoItem}><span style={S.infoLabel}>세대수</span><span style={S.infoValue}>{project.total_households}세대</span></div>
          <div style={S.infoItem}><span style={S.infoLabel}>마감</span><span style={S.infoValue}>{project.finish_level}</span></div>
          <div style={S.infoItem}><span style={S.infoLabel}>기준연도</span><span style={S.infoValue}>{project.year}년</span></div>
          <div style={S.infoItem}><span style={S.infoLabel}>상태</span><span style={S.infoValue}>{project.status}</span></div>
          {engineResult && (
            <>
              <div style={S.infoItem}><span style={S.infoLabel}>추정 총공사비</span><span style={S.infoValue}>{(engineResult.total_estimated_cost / 1e8).toFixed(1)}억원</span></div>
              <div style={S.infoItem}><span style={S.infoLabel}>세대당 원가</span><span style={S.infoValue}>{Math.round(engineResult.cost_per_household / 10000).toLocaleString()}만원</span></div>
            </>
          )}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', marginBottom: 4 }}>
          <div style={S.tabRow}>
            {TABS.map(t => (
              <button
                key={t.key}
                style={{ ...S.tab, background: tab === t.key ? '#fff' : '#e0e8ef', color: tab === t.key ? '#1a5276' : '#666' }}
                onClick={() => setTab(t.key)}
              >{t.label}</button>
            ))}
          </div>
          <button style={S.engineBtn} onClick={runEngine} disabled={engineLoading}>
            {engineLoading ? '⏳ AI 분석 중...' : '▶ AI 단가 매칭 실행'}
          </button>
        </div>

        {tab === 'cost' && <CostTable costs={costs} projectId={id} onReload={loadProject} />}
        {tab === 'anomaly' && <AnomalyPanel projectId={id} costs={costs} />}
        {tab === 'simulation' && <SimulationPanel projectId={id} project={project} />}
      </div>
    </div>
  )
}
