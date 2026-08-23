import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import { ErrorText } from '../components/ui'

export default function Track() {
  const navigate = useNavigate()
  const [number, setNumber] = useState('')
  const [error, setError] = useState<string | null>(null)

  const submit = async (event: React.FormEvent) => {
    event.preventDefault()
    setError(null)
    try {
      const grievance = await api.grievanceByNumber(number.trim())
      navigate(`/grievances/${grievance.id}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Not found')
    }
  }

  return (
    <form className="card mx-auto max-w-md space-y-4" onSubmit={submit}>
      <h1 className="text-lg font-semibold">Track a grievance</h1>
      <div>
        <label className="label" htmlFor="number">Grievance number</label>
        <input id="number" className="input" placeholder="GRV-PU-2026-000001" value={number} onChange={(e) => setNumber(e.target.value)} required />
      </div>
      <ErrorText message={error} />
      <button className="btn-primary w-full" type="submit">Track</button>
    </form>
  )
}
