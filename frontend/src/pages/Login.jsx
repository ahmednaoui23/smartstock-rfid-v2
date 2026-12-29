import { useState } from 'react'
import { Navigate } from 'react-router-dom'
import { ArrowRight } from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'
import { getErrorMessage } from '../services/api'

export default function Login() {
  const { user, login } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (user) return <Navigate to="/" replace />

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      await login(username, password)
    } catch (err) {
      setError(getErrorMessage(err, 'Connexion impossible'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="auth-page min-h-screen px-4 py-6 sm:px-6 lg:px-8">
      <section className="auth-card animate-fade-in mx-auto flex min-h-[calc(100vh-3rem)] w-full max-w-lg flex-col justify-center">
        <div className="space-y-2">
          <p className="text-sm uppercase tracking-[0.2em] text-slate-500">SmartStock</p>
          <h1 className="text-3xl font-semibold tracking-tight text-white sm:text-4xl">Se connecter</h1>
          <p className="text-sm leading-6 text-slate-400 sm:text-base">
            Accédez à votre espace de supervision avec vos identifiants.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="mt-8 space-y-5">
          <div className="space-y-2">
            <label htmlFor="username" className="block text-sm font-medium text-slate-200">Nom d'utilisateur</label>
            <input id="username" value={username} onChange={(e) => setUsername(e.target.value)}
              className="auth-input" autoComplete="username" required />
          </div>

          <div className="space-y-2">
            <label htmlFor="password" className="block text-sm font-medium text-slate-200">Mot de passe</label>
            <input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)}
              className="auth-input" autoComplete="current-password" required />
          </div>

          {error && (
            <p role="alert" className="rounded-xl border border-red-500/20 bg-red-500/10 px-4 py-3 text-sm text-red-300">
              {error}
            </p>
          )}

          <button type="submit" disabled={submitting}
            className="group flex w-full items-center justify-center gap-2 rounded-xl bg-sky-500 px-4 py-3 font-semibold text-white shadow-lg shadow-sky-950/20 transition-all duration-200 hover:-translate-y-0.5 hover:bg-sky-400 focus:outline-none focus:ring-2 focus:ring-sky-200/70 disabled:opacity-60">
            {submitting ? 'Connexion...' : 'Se connecter'}
            <ArrowRight size={18} className="transition-transform duration-200 group-hover:translate-x-0.5" />
          </button>
        </form>
      </section>
    </div>
  )
}
