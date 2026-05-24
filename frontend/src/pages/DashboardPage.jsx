import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { projectApi } from '../services/api'
import NewProjectModal from '../components/NewProjectModal'

const STATUS_LABELS = {
  uploading: { label: '업로드 대기', color: '#e67e22' },
  analyzing: { label: '분석 중', color: '#2980b9' },
  ready: { label: '단가 산정 완료', color: '#27ae60' },
  confirmed: { label: '확정', color: '#1a5276' },
}

const S = {
  page: { minHeight: '100vh', background: '#f0f4f8' },
  nav: { background: '#1a5276', color: '#fff', padding: '16px 32px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' },
  navTitle: { fontSize: 20, fontWeight: 700 },
  navUser: { fontSize: 13 },
  logoutBtn: { background: 'rgba(255,255,255,0.2)', border: 'none', color: '#fff', padding: '6px 14px', borderRadius: 6, cursor: 'pointer', marginLeft: 12 },
  content: { maxWidth: 1100, margin: '0 auto', padding: '32px 24px' },
  header: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 },
  h2: { fontSize: 22, fontWeight: 700, color: '#1a5276' },
  newBtn: { background: '#1a5276', color: '#fff', border: 'none', padding: '10px 22px', borderRadius: 8, fontSize: 15, fontWeight: 700, cursor: 'pointer' },
  grid: { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: 20 },
  card: { background: '#fff', borderRadius: 12, padding: '24px', boxShadow: '0 2px 8px rgba(0,0,0,0.08)', cursor: 'pointer', transition: 'box-shadow 0.2s' },
  cardTitle: { fontSize: 16, fontWeight: 700, color: '#222', marginBottom: 8 },
  cardMeta: { fontSize: 13, color: '#666', marginBottom: 6 },
  badge: { display: 'inline-block', padding: '3px 10px', borderRadius: 20, fontSize: 12, fontWeight: 600, color: '#fff' },
  empty: { textAlign: 'center', color: '#999', padding: '80px 0', fontSize: 15 },
  deleteBtn: { background: 'none', border: 'none', color: '#e74c3c', cursor: 'pointer', fontSize: 18, float: 'right', marginTop: -4 },
}

export default function DashboardPage({ user, setUser }) {
  const [projects, setProjects] = useState([])
  const [showModal, setShowModal] = useState(false)
  const navigate = useNavigate()

  const load = async () => {
    try {
      const res = await projectApi.list()
      setProjects(res.data)
    } catch {}
  }

  useEffect(() => { load() }, [])

  const handleLogout = () => {
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    setUser(null)
  }

  const handleDelete = async (e, id) => {
    e.stopPropagation()
    if (!window.confirm('프로젝트를 삭제하시겠습니까?')) return
    await projectApi.delete(id)
    load()
  }

  return (
    <div style={S.page}>
      <nav style={S.nav}>
        <span style={S.navTitle}>Esti-Loader</span>
        <div style={{ display: 'flex', alignItems: 'center' }}>
          <span style={S.navUser}>{user.name} ({user.role})</span>
          <button style={S.logoutBtn} onClick={handleLogout}>로그아웃</button>
        </div>
      </nav>

      <div style={S.content}>
        <div style={S.header}>
          <h2 style={S.h2}>프로젝트 대시보드</h2>
          <button style={S.newBtn} onClick={() => setShowModal(true)}>+ 신규 프로젝트</button>
        </div>

        {projects.length === 0 ? (
          <div style={S.empty}>
            진행 중인 프로젝트가 없습니다.<br />
            <span style={{ color: '#1a5276', cursor: 'pointer' }} onClick={() => setShowModal(true)}>+ 신규 프로젝트</span> 버튼으로 새 내역서를 업로드해 주세요.
          </div>
        ) : (
          <div style={S.grid}>
            {projects.map(p => {
              const st = STATUS_LABELS[p.status] || { label: p.status, color: '#999' }
              return (
                <div key={p.id} style={S.card} onClick={() => navigate(`/project/${p.id}`)}>
                  <button style={S.deleteBtn} onClick={e => handleDelete(e, p.id)}>×</button>
                  <div style={S.cardTitle}>{p.title}</div>
                  <div style={S.cardMeta}>{p.location} | {p.total_households}세대 | {p.year}년</div>
                  <div style={S.cardMeta}>연면적 {p.total_gfa.toLocaleString()}㎡ | 마감: {p.finish_level}</div>
                  <div style={S.cardMeta}>공종 {p.cost_count}개</div>
                  <span style={{ ...S.badge, background: st.color }}>{st.label}</span>
                </div>
              )
            })}
          </div>
        )}
      </div>

      {showModal && <NewProjectModal onClose={() => setShowModal(false)} onCreated={load} />}
    </div>
  )
}
