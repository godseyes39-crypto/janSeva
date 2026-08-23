import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth'
import { api } from '../api'
import { ErrorText } from '../components/ui'

const DEMO = [
  { label: 'Citizen', mobile: '9333333333' },
  { label: 'Officer', mobile: '9000000001' },
  { label: 'Dept. admin', mobile: '9111111111' },
  { label: 'Super admin', mobile: '9222222222' },
]

export default function Login() {
  const { login, loginWithOtp } = useAuth()
  const navigate = useNavigate()
  const [mode, setMode] = useState<'password' | 'otp'>('password')
  const [identifier, setIdentifier] = useState('9333333333')
  const [password, setPassword] = useState('Password@123')
  const [otp, setOtp] = useState('')
  const [otpSent, setOtpSent] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const go = (role: string) => {
    if (role === 'CITIZEN') navigate('/citizen')
    else if (role === 'OFFICER') navigate('/officer')
    else navigate('/admin')
  }

  const submit = async (event: React.FormEvent) => {
    event.preventDefault()
    setBusy(true)
    setError(null)
    try {
      const user = mode === 'password' ? await login(identifier, password) : await loginWithOtp(identifier, otp)
      go(user.role)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed')
    } finally {
      setBusy(false)
    }
  }

  const sendOtp = async () => {
    setError(null)
    try {
      const { demo_otp } = await api.sendOtp(identifier)
      setOtpSent(demo_otp)
      setOtp(demo_otp)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not send OTP')
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center px-4">
      <div className="w-full max-w-md">
        <div className="mb-6 text-center">
          <h1 className="text-3xl font-bold text-blue-700">JanSeva AI</h1>
          <p className="text-sm text-slate-500">Multilingual citizen grievance management</p>
        </div>
        <form className="card space-y-4" onSubmit={submit}>
          <div className="flex gap-2">
            {(['password', 'otp'] as const).map((option) => (
              <button
                key={option}
                type="button"
                onClick={() => setMode(option)}
                className={`flex-1 rounded-lg px-3 py-2 text-sm font-medium ${
                  mode === option ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-600'
                }`}
              >
                {option === 'password' ? 'Password' : 'Mobile OTP'}
              </button>
            ))}
          </div>

          <div>
            <label className="label" htmlFor="identifier">
              {mode === 'password' ? 'Mobile or email' : 'Mobile number'}
            </label>
            <input
              id="identifier"
              className="input"
              value={identifier}
              onChange={(event) => setIdentifier(event.target.value)}
              required
            />
          </div>

          {mode === 'password' ? (
            <div>
              <label className="label" htmlFor="password">Password</label>
              <input
                id="password"
                type="password"
                className="input"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
            </div>
          ) : (
            <div>
              <label className="label" htmlFor="otp">OTP</label>
              <div className="flex gap-2">
                <input id="otp" className="input" value={otp} onChange={(event) => setOtp(event.target.value)} />
                <button type="button" className="btn-secondary whitespace-nowrap" onClick={sendOtp}>
                  Send OTP
                </button>
              </div>
              {otpSent ? <p className="mt-1 text-xs text-emerald-600">Demo OTP: {otpSent}</p> : null}
            </div>
          )}

          <ErrorText message={error} />
          <button className="btn-primary w-full" type="submit" disabled={busy}>
            {busy ? 'Signing in…' : 'Sign in'}
          </button>
          <p className="text-center text-sm text-slate-500">
            New citizen? <Link className="font-medium text-blue-600" to="/register">Create an account</Link>
          </p>
        </form>

        <div className="card mt-4">
          <p className="mb-2 text-xs font-semibold uppercase text-slate-500">Demo accounts (password Password@123)</p>
          <div className="flex flex-wrap gap-2">
            {DEMO.map((account) => (
              <button
                key={account.mobile}
                type="button"
                className="btn-secondary text-xs"
                onClick={() => {
                  setMode('password')
                  setIdentifier(account.mobile)
                  setPassword('Password@123')
                }}
              >
                {account.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
