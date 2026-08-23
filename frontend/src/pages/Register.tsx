import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth'
import { ErrorText } from '../components/ui'

export default function Register() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({
    name: '',
    mobile: '',
    email: '',
    password: '',
    preferred_language: 'en',
    city: 'Pune',
    district: 'Pune',
    address: '',
  })
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const update = (key: string, value: string) => setForm((prev) => ({ ...prev, [key]: value }))

  const submit = async (event: React.FormEvent) => {
    event.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await register(form)
      navigate('/citizen')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center px-4 py-10">
      <form className="card w-full max-w-lg space-y-4" onSubmit={submit}>
        <h1 className="text-xl font-semibold">Create citizen account</h1>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="label" htmlFor="name">Full name</label>
            <input id="name" className="input" required value={form.name} onChange={(e) => update('name', e.target.value)} />
          </div>
          <div>
            <label className="label" htmlFor="mobile">Mobile</label>
            <input id="mobile" className="input" required value={form.mobile} onChange={(e) => update('mobile', e.target.value)} />
          </div>
          <div>
            <label className="label" htmlFor="email">Email (optional)</label>
            <input id="email" type="email" className="input" value={form.email} onChange={(e) => update('email', e.target.value)} />
          </div>
          <div>
            <label className="label" htmlFor="password">Password</label>
            <input id="password" type="password" className="input" required minLength={6} value={form.password} onChange={(e) => update('password', e.target.value)} />
          </div>
          <div>
            <label className="label" htmlFor="language">Preferred language</label>
            <select id="language" className="input" value={form.preferred_language} onChange={(e) => update('preferred_language', e.target.value)}>
              <option value="en">English</option>
              <option value="hi">हिन्दी</option>
              <option value="mr">मराठी</option>
            </select>
          </div>
          <div>
            <label className="label" htmlFor="city">City</label>
            <input id="city" className="input" value={form.city} onChange={(e) => update('city', e.target.value)} />
          </div>
        </div>
        <div>
          <label className="label" htmlFor="address">Address</label>
          <input id="address" className="input" value={form.address} onChange={(e) => update('address', e.target.value)} />
        </div>
        <ErrorText message={error} />
        <button className="btn-primary w-full" type="submit" disabled={busy}>
          {busy ? 'Creating…' : 'Create account'}
        </button>
        <p className="text-center text-sm text-slate-500">
          Already registered? <Link className="font-medium text-blue-600" to="/login">Sign in</Link>
        </p>
      </form>
    </div>
  )
}
