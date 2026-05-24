import React, { useState, useEffect } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import LoginPage from './pages/LoginPage'
import DashboardPage from './pages/DashboardPage'
import ProjectPage from './pages/ProjectPage'

export default function App() {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('token')
    if (token) {
      const stored = localStorage.getItem('user')
      if (stored) setUser(JSON.parse(stored))
    }
    setLoading(false)
  }, [])

  if (loading) return <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100vh', color: '#1a5276' }}>로딩 중...</div>

  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to="/" /> : <LoginPage setUser={setUser} />} />
      <Route path="/" element={user ? <DashboardPage user={user} setUser={setUser} /> : <Navigate to="/login" />} />
      <Route path="/project/:id" element={user ? <ProjectPage user={user} /> : <Navigate to="/login" />} />
    </Routes>
  )
}
