import { useEffect, useState } from 'react'
import { currentUser, getTokens, logout } from './services/api'
import type { User } from './types'
import { LoginPage } from './pages/LoginPage'
import { DashboardPage } from './pages/DashboardPage'

export default function App() {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(Boolean(getTokens()))

  useEffect(() => {
    if (!getTokens()) return
    currentUser()
      .then(setUser)
      .catch(() => logout())
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return <div className="loading-screen"><div className="spinner" /><span>Carregando seu ambiente...</span></div>
  }

  if (!user) return <LoginPage onAuthenticated={setUser} />

  return (
    <DashboardPage
      user={user}
      onLogout={async () => {
        await logout()
        setUser(null)
      }}
    />
  )
}

