import { useState } from 'react'
import { Link } from 'react-router'
import { apiFetch, setAuthToken } from './api'
import Frames from './Frames'

const input = 'mt-1 w-full border-b-2 border-cocoa/30 bg-transparent py-2 text-lg outline-none focus:border-flame'

export default function AuthForm({ mode, onAuth }) {
    const [error, setError] = useState('')
    const [busy, setBusy] = useState(false)
    const [show, setShow] = useState(false)
    const isLogin = mode === 'login'

    async function submit(e) {
        e.preventDefault()
        setError('')
        const { email, password, confirm } = Object.fromEntries(new FormData(e.target))
        if (!isLogin && password !== confirm) return setError('The passwords do not match.')

        setBusy(true)
        try {
            const res = await apiFetch(`/api/auth/${mode}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email: email.trim(), password }),
            })
            const data = await res.json().catch(() => null)
            if (res.ok && data) {
                if (data.token) setAuthToken(data.token)
                return onAuth(data)
            }
            if (res.status === 422) setError('Enter a valid email and a password of 8+ characters.')
            else setError(data?.detail || 'The server is not responding. Check that the backend is running.')
        } catch {
            setError('Could not connect. Try again.')
        }
        setBusy(false)
    }

    const type = show ? 'text' : 'password'

    return (
        <div className="grid min-h-screen bg-peach font-body text-cocoa md:grid-cols-2">
            <aside className="hidden flex-col justify-between overflow-hidden bg-flame p-10 md:flex">
                <Link to="/" className="font-display text-xl font-extrabold">Short Studio</Link>
                <Frames />
                <p className="font-display text-3xl font-extrabold">One idea is enough to begin.</p>
            </aside>

            <main className="flex items-center justify-center p-8">
                <form onSubmit={submit} className="w-full max-w-sm space-y-6">
                    <Link to="/" className="font-display font-extrabold md:hidden">Short Studio</Link>
                    <h1 className="font-display text-4xl font-extrabold">
                        {isLogin ? 'Welcome back' : 'Create your account'}
                    </h1>
                    <label className="block">Email
                        <input className={input} name="email" type="email" autoComplete="email" required />
                    </label>
                    <label className="block">Password
                        <input className={input} name="password" type={type} minLength="8" maxLength="128"
                            autoComplete={isLogin ? 'current-password' : 'new-password'} required />
                    </label>
                    {!isLogin && (
                        <label className="block">Confirm password
                            <input className={input} name="confirm" type={type} autoComplete="new-password" required />
                        </label>
                    )}
                    <label className="flex items-center gap-2 text-sm">
                        <input type="checkbox" className="accent-flame" onChange={(e) => setShow(e.target.checked)} />
                        Show password
                    </label>
                    {error && <p role="alert" className="text-ember font-semibold">{error}</p>}
                    <button disabled={busy}
                        className="w-full rounded-full bg-cocoa py-4 font-semibold text-peach hover:bg-ember disabled:opacity-50">
                        {busy ? 'Please wait...' : isLogin ? 'Log in' : 'Create account'}
                    </button>
                    <p>
                        {isLogin ? 'New here? ' : 'Already registered? '}
                        <Link className="font-semibold text-ember underline" to={isLogin ? '/register' : '/login'}>
                            {isLogin ? 'Create an account' : 'Log in'}
                        </Link>
                    </p>
                </form>
            </main>
        </div>
    )
}