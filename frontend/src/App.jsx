import { useEffect, useState } from 'react'
import { Link, Navigate, NavLink, Route, Routes } from 'react-router'
import { apiFetch, setAuthToken } from './api'
import Dashboard from './Dashboard'
import Landing from './Landing'
import AuthForm from './AuthForm'

const page = 'flex min-h-screen items-center justify-center bg-peach font-body text-cocoa'

const LINKS = [['dashboard', 'Create'], ['history', 'History'], ['samples', 'Samples'], ['profile', 'Profile']]

function Navbar({ user, onLogout }) {
  return (
    <nav className="sticky top-0 z-10 flex flex-wrap items-center justify-between gap-3 bg-cocoa px-6 py-3 font-body text-sm text-peach">
      <Link to="/dashboard" className="font-display text-base font-extrabold">Short Studio</Link>
      <div className="order-last flex w-full justify-between gap-6 sm:order-none sm:w-auto">
        {LINKS.map(([id, label]) => (
          <NavLink key={id} to={`/${id}`}
            className={({ isActive }) => `font-semibold hover:text-apricot ${isActive ? 'text-apricot underline underline-offset-8' : ''}`}>
            {label}
          </NavLink>
        ))}
      </div>
      <div className="flex items-center gap-4">
        <Link to="/profile" aria-label={`Profile of ${user.email}`}
          className="flex size-8 items-center justify-center rounded-full bg-flame font-extrabold text-cocoa">
          {user.email[0].toUpperCase()}
        </Link>
        <button className="font-semibold text-apricot" onClick={onLogout}>Log out</button>
      </div>
    </nav>
  )
}

export default function App() {
  const [user, setUser] = useState(undefined) // undefined = still checking

  useEffect(() => {
    apiFetch('/api/auth/me')
      .then((res) => (res.ok ? res.json() : null))
      .then(setUser)
      .catch(() => setUser(null))
  }, [])

  async function logout() {
    try {
      const res = await apiFetch('/api/auth/logout', { method: 'POST' })
      if (!res.ok) throw new Error()
      setAuthToken(null)
      setUser(null)
    } catch {
      window.alert('Could not log out. Check that the backend is running.')
    }
  }

  if (user === undefined) return <main className={page}>Loading...</main>

  const guest = (element) => (user ? <Navigate to="/dashboard" replace /> : element)

  return (
    <Routes>
      <Route path="/" element={guest(<Landing />)} />
      <Route path="/login" element={guest(<AuthForm key="login" mode="login" onAuth={setUser} />)} />
      <Route path="/register" element={guest(<AuthForm key="register" mode="register" onAuth={setUser} />)} />
      <Route path="/:section" element={user ? (
        <>
          <Navbar user={user} onLogout={logout} />
          <Dashboard user={user} />
        </>
      ) : <Navigate to="/login" replace />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}