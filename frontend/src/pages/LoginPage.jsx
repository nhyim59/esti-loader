import React, { useState } from 'react'
import { authApi } from '../services/api'

const S = {
  page: { minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'linear-gradient(135deg, #1a5276 0%, #2e86c1 100%)' },
  card: { background: '#fff', borderRadius: 16, padding: '48px 40px', width: 400, boxShadow: '0 20px 60px rgba(0,0,0,0.2)' },
  logo: { textAlign: 'center', marginBottom: 32 },
  title: { fontSize: 28, fontWeight: 700, color: '#1a5276', marginBottom: 4 },
  sub: { fontSize: 13, color: '#888' },
  label: { display: 'block', fontSize: 13, color: '#555', marginBottom: 6, fontWeight: 600 },
  input: { width: '100%', padding: '11px 14px', border: '1px solid #ddd', borderRadius: 8, fontSize: 14, outline: 'none', marginBottom: 16 },
  btn: { width: '100%', padding: '13px', background: '#1a5276', color: '#fff', border: 'none', borderRadius: 8, fontSize: 15, fontWeight: 700, cursor: 'pointer' },
  err: { color: '#e74c3c', fontSize: 13, marginBottom: 12, textAlign: 'center' },
  hint: { marginTop: 16, fontSize: 12, color: '#aaa', textAlign: 'center' },
}

export default function LoginPage({ setUser }) {
  const [email, setEmail] = useState('estimator@esti-loader.com')
  const [password, setPassword] = useState('test1234')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleLogin = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const res = await authApi.login(email, password)
      localStorage.setItem('token', res.data.access_token)
      localStorage.setItem('user', JSON.stringify(res.data.user))
      setUser(res.data.user)
    } catch {
      setError('이메일 또는 비밀번호가 올바르지 않습니다.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={S.page}>
      <div style={S.card}>
        <div style={S.logo}>
          <div style={S.title}>Esti-Loader</div>
          <div style={S.sub}>건설공사 최적단가 산정 AI 시스템</div>
        </div>
        <form onSubmit={handleLogin}>
          {error && <div style={S.err}>{error}</div>}
          <label style={S.label}>이메일</label>
          <input style={S.input} type="email" value={email} onChange={e => setEmail(e.target.value)} required />
          <label style={S.label}>비밀번호</label>
          <input style={S.input} type="password" value={password} onChange={e => setPassword(e.target.value)} required />
          <button style={S.btn} type="submit" disabled={loading}>
            {loading ? '로그인 중...' : '로그인'}
          </button>
        </form>
        <div style={S.hint}>
          테스트 계정: estimator@esti-loader.com / test1234
        </div>
      </div>
    </div>
  )
}
