import React, { useState } from 'react'
import { engineApi } from '../services/api'

const S = {
  wrap: { background: '#fff', borderRadius: 12, padding: 20, boxShadow: '0 2px 8px rgba(0,0,0,0.06)' },
  toolbar: { display: 'flex', gap: 10, marginBottom: 14, alignItems: 'center' },
  search: { padding: '8px 12px', border: '1px solid #ddd', borderRadius: 7, fontSize: 13, width: 220 },
  table: { width: '100%', borderCollapse: 'collapse', fontSize: 13 },
  th: { background: '#1a5276', color: '#fff', padding: '9px 10px', textAlign: 'left' },
  td: { padding: '8px 10px', borderBottom: '1px solid #eee', verticalAlign: 'middle' },
  anomalyRow: { background: '#fff5f5' },
  badge: { padding: '2px 8px', borderRadius: 12, fontSize: 11, fontWeight: 700, color: '#fff' },
  refBtn: { background: 'none', border: '1px solid #1a5276', color: '#1a5276', borderRadius: 5, padding: '2px 8px', fontSize: 11, cursor: 'pointer' },
  empty: { textAlign: 'center', color: '#aaa', padding: '40px 0' },
  reportBtn: { marginLeft: 'auto', background: '#2980b9', color: '#fff', border: 'none', padding: '8px 18px', borderRadius: 7, fontWeight: 600, fontSize: 13, cursor: 'pointer' },
}

export default function CostTable({ costs, projectId }) {
  const [search, setSearch] = useState('')
  const [showRef, setShowRef] = useState(null)

  const filtered = costs.filter(c =>
    !search || (c.item_name || '').includes(search) || (c.std_code || '').includes(search) || (c.category || '').includes(search)
  )

  const openReport = () => {
    window.open(engineApi.reportUrl(projectId), '_blank')
  }

  return (
    <div style={S.wrap}>
      <div style={S.toolbar}>
        <input style={S.search} placeholder="품명 / 공종코드 검색" value={search} onChange={e => setSearch(e.target.value)} />
        <span style={{ fontSize: 13, color: '#888' }}>{filtered.length}개 항목</span>
        <button style={S.reportBtn} onClick={openReport}>📄 리포트 다운로드</button>
      </div>

      {filtered.length === 0 ? (
        <div style={S.empty}>
          {costs.length === 0
            ? 'AI 엔진을 가동하여 2026년 추정 실행예산을 편성하세요.'
            : '검색 결과가 없습니다.'}
        </div>
      ) : (
        <div style={{ overflowX: 'auto' }}>
          <table style={S.table}>
            <thead>
              <tr>
                <th style={S.th}>코드</th>
                <th style={S.th}>공종</th>
                <th style={S.th}>품명</th>
                <th style={S.th}>규격</th>
                <th style={{ ...S.th, textAlign: 'right' }}>수량</th>
                <th style={S.th}>단위</th>
                <th style={{ ...S.th, textAlign: 'right' }}>단가(원)</th>
                <th style={{ ...S.th, textAlign: 'right' }}>금액(원)</th>
                <th style={S.th}>편차</th>
                <th style={S.th}>근거</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map(c => {
                const isAnom = c.is_anomaly
                const amount = c.unit_price ? c.unit_price * c.quantity : null
                return (
                  <React.Fragment key={c.id}>
                    <tr style={isAnom ? S.anomalyRow : {}}>
                      <td style={S.td}><code style={{ fontSize: 11 }}>{c.std_code}</code></td>
                      <td style={S.td}>{c.category}</td>
                      <td style={S.td}>{c.item_name}</td>
                      <td style={{ ...S.td, fontSize: 11, color: '#888' }}>{c.spec}</td>
                      <td style={{ ...S.td, textAlign: 'right' }}>{c.quantity?.toLocaleString(undefined, { maximumFractionDigits: 2 })}</td>
                      <td style={S.td}>{c.unit}</td>
                      <td style={{ ...S.td, textAlign: 'right' }}>{c.unit_price ? Math.round(c.unit_price).toLocaleString() : '-'}</td>
                      <td style={{ ...S.td, textAlign: 'right' }}>{amount ? Math.round(amount).toLocaleString() : '-'}</td>
                      <td style={S.td}>
                        {isAnom && <span style={{ ...S.badge, background: '#e74c3c' }}>⚠ {c.anomaly_deviation > 0 ? '+' : ''}{c.anomaly_deviation?.toFixed(1)}%</span>}
                        {!isAnom && c.anomaly_deviation !== null && c.anomaly_deviation !== undefined && (
                          <span style={{ color: '#27ae60', fontSize: 12 }}>{c.anomaly_deviation > 0 ? '+' : ''}{c.anomaly_deviation?.toFixed(1)}%</span>
                        )}
                      </td>
                      <td style={S.td}>
                        {c.source_refs?.length > 0 && (
                          <button style={S.refBtn} onClick={() => setShowRef(showRef === c.id ? null : c.id)}>
                            근거 {c.source_refs.length}건
                          </button>
                        )}
                      </td>
                    </tr>
                    {showRef === c.id && c.source_refs && (
                      <tr>
                        <td colSpan={10} style={{ background: '#f8fbff', padding: '10px 16px' }}>
                          <strong style={{ fontSize: 12 }}>산출 근거</strong>
                          <table style={{ width: '100%', fontSize: 12, marginTop: 6, borderCollapse: 'collapse' }}>
                            <thead>
                              <tr>
                                <th style={{ textAlign: 'left', padding: '4px 8px', background: '#e8f0fe' }}>참조 현장</th>
                                <th style={{ padding: '4px 8px', background: '#e8f0fe' }}>연도</th>
                                <th style={{ padding: '4px 8px', background: '#e8f0fe' }}>원본단가</th>
                                <th style={{ padding: '4px 8px', background: '#e8f0fe' }}>조정단가</th>
                                <th style={{ padding: '4px 8px', background: '#e8f0fe' }}>유사도</th>
                              </tr>
                            </thead>
                            <tbody>
                              {c.source_refs.map((r, i) => (
                                <tr key={i}>
                                  <td style={{ padding: '3px 8px' }}>{r.project_title}</td>
                                  <td style={{ padding: '3px 8px', textAlign: 'center' }}>{r.year}</td>
                                  <td style={{ padding: '3px 8px', textAlign: 'right' }}>{Math.round(r.original_price).toLocaleString()}</td>
                                  <td style={{ padding: '3px 8px', textAlign: 'right' }}>{Math.round(r.adjusted_price).toLocaleString()}</td>
                                  <td style={{ padding: '3px 8px', textAlign: 'center' }}>{(r.similarity * 100).toFixed(1)}%</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </td>
                      </tr>
                    )}
                  </React.Fragment>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
