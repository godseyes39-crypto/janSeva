import { useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import { ErrorText } from '../components/ui'
import { useAuth } from '../auth'

const LANGUAGES = [
  { code: 'en', label: 'English', speech: 'en-IN' },
  { code: 'hi', label: 'हिन्दी', speech: 'hi-IN' },
  { code: 'mr', label: 'मराठी', speech: 'mr-IN' },
]

interface SpeechRecognitionLike {
  lang: string
  interimResults: boolean
  continuous: boolean
  start: () => void
  stop: () => void
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null
  onerror: (() => void) | null
  onend: (() => void) | null
}

function createRecognition(lang: string): SpeechRecognitionLike | null {
  const win = window as unknown as {
    SpeechRecognition?: new () => SpeechRecognitionLike
    webkitSpeechRecognition?: new () => SpeechRecognitionLike
  }
  const Ctor = win.SpeechRecognition ?? win.webkitSpeechRecognition
  if (!Ctor) return null
  const recognition = new Ctor()
  recognition.lang = lang
  recognition.interimResults = false
  recognition.continuous = false
  return recognition
}

export default function NewGrievance() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [text, setText] = useState('')
  const [language, setLanguage] = useState(user?.preferred_language ?? 'en')
  const [address, setAddress] = useState('')
  const [coords, setCoords] = useState<{ lat: number; lon: number } | null>(null)
  const [files, setFiles] = useState<File[]>([])
  const [listening, setListening] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null)

  const toggleVoice = () => {
    if (listening) {
      recognitionRef.current?.stop()
      setListening(false)
      return
    }
    const speechLang = LANGUAGES.find((item) => item.code === language)?.speech ?? 'en-IN'
    const recognition = createRecognition(speechLang)
    if (!recognition) {
      setError('Voice input is not supported in this browser. Please type or upload an audio file.')
      return
    }
    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript
      setText((prev) => (prev ? `${prev} ${transcript}` : transcript))
    }
    recognition.onerror = () => setListening(false)
    recognition.onend = () => setListening(false)
    recognitionRef.current = recognition
    recognition.start()
    setListening(true)
  }

  const useMyLocation = () => {
    navigator.geolocation?.getCurrentPosition(
      (position) => setCoords({ lat: position.coords.latitude, lon: position.coords.longitude }),
      () => setError('Could not read your location. You can still type the address.'),
    )
  }

  const submit = async (event: React.FormEvent) => {
    event.preventDefault()
    setBusy(true)
    setError(null)
    try {
      const grievance = await api.createGrievance({
        text,
        language,
        address_text: address || null,
        latitude: coords?.lat ?? null,
        longitude: coords?.lon ?? null,
      })
      for (const file of files) {
        await api.uploadAttachment(grievance.id, file)
      }
      navigate(`/grievances/${grievance.id}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not submit the grievance')
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="card mx-auto max-w-3xl space-y-5" onSubmit={submit}>
      <div>
        <h1 className="text-xl font-semibold">Report a civic issue</h1>
        <p className="text-sm text-slate-500">
          Write in English, Hindi or Marathi — the AI detects the language, classifies the issue and routes it to the
          right department.
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {LANGUAGES.map((item) => (
          <button
            key={item.code}
            type="button"
            onClick={() => setLanguage(item.code)}
            className={`rounded-lg px-3 py-1.5 text-sm ${
              language === item.code ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-600'
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      <div>
        <label className="label" htmlFor="text">Describe the problem</label>
        <textarea
          id="text"
          className="input min-h-40"
          required
          minLength={5}
          value={text}
          onChange={(event) => setText(event.target.value)}
          placeholder="e.g. Water has not been supplied in our lane for three days"
        />
        <button type="button" className="btn-secondary mt-2" onClick={toggleVoice}>
          {listening ? '● Stop recording' : '🎤 Speak instead'}
        </button>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label className="label" htmlFor="address">Location / landmark</label>
          <input id="address" className="input" value={address} onChange={(event) => setAddress(event.target.value)} />
        </div>
        <div>
          <span className="label">GPS</span>
          <button type="button" className="btn-secondary w-full" onClick={useMyLocation}>
            {coords ? `${coords.lat.toFixed(4)}, ${coords.lon.toFixed(4)}` : 'Use my current location'}
          </button>
        </div>
      </div>

      <div>
        <label className="label" htmlFor="files">Photos, documents or audio (optional)</label>
        <input
          id="files"
          type="file"
          multiple
          className="input"
          accept="image/*,audio/*,.pdf,.doc,.docx,.txt"
          onChange={(event) => setFiles(Array.from(event.target.files ?? []))}
        />
        {files.length > 0 ? <p className="mt-1 text-xs text-slate-500">{files.length} file(s) selected</p> : null}
      </div>

      <ErrorText message={error} />
      <button className="btn-primary" type="submit" disabled={busy}>
        {busy ? 'Submitting…' : 'Submit grievance'}
      </button>
    </form>
  )
}
