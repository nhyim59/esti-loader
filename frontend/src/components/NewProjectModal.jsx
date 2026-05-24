import React, { useState } from 'react'
import { projectApi } from '../services/api'

const REGIONS = ['서울', '경기', '인천', '부산', '대구', '광주', '대전', '울산', '세종', '강원', '충남', '충북', '전남', '전북', '경남', '경북', '제주']

const S = {
  overlay: { position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000 },
  modal: { background: '#fff', borderRadius: 14, padding: '32px', width: 500, maxHeight: '90vh', overflowY: 'auto' },
  title: { fontSize: 20, fontWeight: 700, color: '#1a5276', marginBottom: 24 },
  row: { marginBottom: 16 },
  label: { display: 'block', fontSize: 13, color: '#555', marginBottom: 5, fontWeight: 600 },
  input: { width: '100%', padding: '9px 12px', border: '1px solid #ddd', borderRadius: 7, fontSize: 14 },
  select: { width: '100%', padding: '9px 12px', border: '1px solid #ddd', borderRadius: 7, fontSize: 14 },
  btn: { background: '#1a5276', color: '#fff', border: 'none', padding: '11px 24px', borderRadius: 8, fontSize: 14, fontWeight: 700, cursor: 'pointer' },
  cancel: { background: '#f0f0f0', color: '#555', border: 'none', padding: '11px 24px', borderRadius: 8, fontSize: 14, cursor: 'pointer', marginLeft: 10 },
  fileArea: { border: '2px dashed #ccc', borderRadius: 8, padding: '20px', textAlign: 'center', cursor: 'pointer', marginTop: 8 },
  err: { color: '#e74c3c', fontSize: 13, marginTop: 8 },
}

export default function NewProjectModal({ onClose, onCreated }) {
  const [step, setStep] = useState(1)
  const [form, setForm] = useState({
    title: '', location: '', region_code: '서울', total_gfa: '', total_households: '',
    finish_level: 'standard', construction_period_months: '', year: new Date().getFullYear(),
  })
  const [file, setFile] = useState(null)
  const [createdId, setCreatedId] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [uploadResult, setUploadResult] = useState(null)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const res = await projectApi.create({
        ...form,
        total_gfa: parseFloat(form.total_gfa),
        total_households: parseInt(form.total_households),
        construction_period_months: form.construction_period_months ? parseInt(form.construction_period_months) : null,
        year: parseInt(form.year),
      })
      setCreatedId(res.data.id)
      setStep(2)
    } catch (err) {
      setError(err.response?.data?.detail || '프로젝트 생성 실패')
    } finally {
      setLoading(false)
    }
  }

  const handleUpload = async () => {
    if (!file) { setError('파일을 선택해 주세요.'); return }
    setLoading(true)
    setError('')
    try {
      const res = await projectApi.upload(createdId, file)
      setUploadResult(res.data)
      setStep(3)
      onCreated()
    } catch (err) {
      setError(err.response?.data?.detail || '업로드 실패. xlsx 파일을 확인해 주세요.')
    } finally {
      setLoading(false)
    }
  }

  const f = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  return (
    <div style={S.overlay} onClick={onClose}>
      <div style={S.modal} onClick={e => e.stopPropagation()}>
        <div style={S.title}>신규 프로젝트 {step === 1 ? '— 기본 정보' : step === 2 ? '— 내역서 업로드' : '— 완료'}</div>

        {step === 1 && (
          <form onSubmit={handleSubmit}>
            <div style={S.row}>
              <label style={S.label}>프로젝트명 *</label>
              <input style={S.input} value={form.title} onChange={f('title')} required placeholder="예: 힐스테이트 강남 센트럴" />
            </div>
            <div style={S.row}>
              <label style={S.label}>위치 *</label>
              <input style={S.input} value={form.location} onChange={f('location')} required placeholder="서울시 강남구 역삼동" />
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
              <div style={S.row}>
                <label style={S.label}>지역 *</label>
                <select style={S.select} value={form.region_code} onChange={f('region_code')}>
                  {REGIONS.map(r => <option key={r} value={r}>{r}</option>)}
                </select>
              </div>
              <div style={S.row}>
                <label style={S.label}>마감수준 *</label>
                <select style={S.select} value={form.finish_level} onChange={f('finish_level')}>
                  <option value="basic">기본</option>
                  <option value="standard">표준</option>
                  <option value="premium">프리미엄</option>
                </select>
              </div>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
              <div style={S.row}>
                <label style={S.label}>연면적(㎡) *</label>
                <input style={S.input} type="number" value={form.total_gfa} onChange={f('total_gfa')} required placeholder="30000" />
              </div>
              <div style={S.row}>
                <label style={S.label}>세대수 *</label>
                <input style={S.input} type="number" value={form.total_households} onChange={f('total_households')} required placeholder="400" />
              </div>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
              <div style={S.row}>
                <label style={S.label}>공사기간(개월)</label>
                <input style={S.input} type="number" value={form.construction_period_months} onChange={f('construction_period_months')} placeholder="30" />
              </div>
              <div style={S.row}>
                <label style={S.label}>기준연도 *</label>
                <input style={S.input} type="number" value={form.year} onChange={f('year')} required />
              </div>
            </div>
            {error && <div style={S.err}>{error}</div>}
            <div>
              <button style={S.btn} type="submit" disabled={loading}>{loading ? '생성 중...' : '다음 →'}</button>
              <button style={S.cancel} type="button" onClick={onClose}>취소</button>
            </div>
          </form>
        )}

        {step === 2 && (
          <div>
            <p style={{ color: '#555', marginBottom: 16, fontSize: 14 }}>수량 내역서 Excel(.xlsx)을 업로드하세요. AI가 스키마를 자동 탐지합니다.</p>
            <div style={S.fileArea} onClick={() => document.getElementById('file-inp').click()}>
              {file ? <span style={{ color: '#1a5276', fontWeight: 600 }}>📄 {file.name}</span> : <span style={{ color: '#999' }}>클릭하여 파일 선택 (xlsx)</span>}
              <input id="file-inp" type="file" accept=".xlsx,.xls" style={{ display: 'none' }} onChange={e => setFile(e.target.files[0])} />
            </div>
            {error && <div style={S.err}>{error}</div>}
            <div style={{ marginTop: 20 }}>
              <button style={S.btn} onClick={handleUpload} disabled={loading}>{loading ? '업로드 중...' : '업로드'}</button>
              <button style={S.cancel} onClick={onClose}>건너뛰기</button>
            </div>
          </div>
        )}

        {step === 3 && uploadResult && (
          <div>
            <p style={{ color: '#27ae60', fontWeight: 700, marginBottom: 12 }}>✅ 업로드 및 정규화 완료!</p>
            <p style={{ color: '#555', fontSize: 14 }}>시트: <strong>{uploadResult.detected_sheet}</strong></p>
            <p style={{ color: '#555', fontSize: 14 }}>파싱 행수: <strong>{uploadResult.row_count}개</strong></p>
            <p style={{ color: '#555', fontSize: 14 }}>표준공종코드: <strong>{uploadResult.has_std_code ? '있음' : '없음 (AI 자동 매핑)'}</strong></p>
            {uploadResult.warnings?.length > 0 && (
              <div style={{ background: '#fff3cd', padding: 10, borderRadius: 6, marginTop: 8, fontSize: 13 }}>
                ⚠️ {uploadResult.warnings.join(', ')}
              </div>
            )}
            <div style={{ marginTop: 20 }}>
              <button style={S.btn} onClick={onClose}>대시보드로 돌아가기</button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
