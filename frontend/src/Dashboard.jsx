import { useEffect, useRef, useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router'
import { apiFetch, mediaUrl, setAuthToken } from './api'

const STEPS = ['Generating Script', 'Generating Visuals & Voiceover', 'Rendering MP4']
const SAMPLES = [1, 2, 3].map((n) => `/samples/sample${n}.mp4`)
const field = 'mt-1 w-full text-sm rounded-lg border border-cocoa/20 bg-white p-3 focus:border-flame'
const select = 'rounded-full border border-cocoa/20 bg-white px-4 py-2 text-sm'
const button = 'rounded-full bg-cocoa px-5 py-2 text-sm font-semibold text-peach hover:bg-ember disabled:opacity-40'
const heading = 'font-display text-lg font-extrabold'

function Spinner() {
  return <span aria-hidden="true"
    className="inline-block size-5 shrink-0 animate-spin rounded-full border-2 border-flame border-t-transparent" />
}

async function api(url, body) {
  const res = await apiFetch(url, body && {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (res.status === 401) {
    setAuthToken(null)
    window.location.assign('/login')
    return new Promise(() => {})
  }
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    const detail = data?.detail
    throw new Error(typeof detail === 'string' ? detail : `Request failed (${res.status})`)
  }
  return data
}

const FIELDS = [
  ['name', 'Name', 'text', 80],
  ['dob', 'Date of birth', 'date'],
  ['profession', 'Profession', 'text', 80],
  ['location', 'Location', 'text', 80],
  ['bio', 'About you', 'text', 300],
]

function Profile({ user, history }) {
  const [saved, setSaved] = useState(null) // null = not loaded yet
  const [draft, setDraft] = useState(null) // null = not editing
  const [note, setNote] = useState('')

  useEffect(() => {
    api('/api/profile').then(setSaved).catch((e) => setNote(e.message))
  }, [])

  async function save(e) {
    e.preventDefault()
    try {
      setSaved(await api('/api/profile', draft))
      setDraft(null)
      setNote('Profile saved.')
    } catch (err) {
      setNote(err.message)
    }
  }

  return (
    <section className="space-y-3">
      <h2 className={heading}>Your profile</h2>
      <div className="space-y-5 rounded-2xl bg-white p-6">
        <div className="flex flex-wrap items-center gap-4">
          <div className="flex size-14 items-center justify-center rounded-full bg-flame font-display text-xl font-extrabold">
            {(saved?.name || user.email)[0].toUpperCase()}
          </div>
          <div className="flex-1">
            <p className="font-semibold">{saved?.name || 'Add your name'}</p>
            <p className="break-all">{user.email}</p>
            <p className="text-cocoa/60">Videos saved: {history.length >= 30 ? '30+' : history.length}</p>
          </div>
          {saved && !draft && (
            <button className={button} onClick={() => { setDraft(saved); setNote('') }}>Edit profile</button>
          )}
        </div>

        {draft ? (
          <form onSubmit={save} className="grid gap-4 sm:grid-cols-2">
            {FIELDS.map(([key, label, type, max]) => (
              <label key={key} className="block">{label}
                <input className={field} type={type} maxLength={max} value={draft[key] || ''}
                  max={type === 'date' ? new Date().toISOString().slice(0, 10) : undefined}
                  onChange={(e) => setDraft({ ...draft, [key]: e.target.value })} />
              </label>
            ))}
            <div className="flex items-center gap-4 sm:col-span-2">
              <button className={button}>Save changes</button>
              <button type="button" className="font-semibold text-ember underline"
                onClick={() => { setDraft(null); setNote('') }}>Cancel</button>
            </div>
          </form>
        ) : (
          <dl className="grid gap-4 sm:grid-cols-2">
            {FIELDS.map(([key, label]) => (
              <div key={key}>
                <dt className="text-cocoa/60">{label}</dt>
                <dd className="break-words font-semibold">{saved?.[key] || 'Not added'}</dd>
              </div>
            ))}
          </dl>
        )}
        {note && <p role="status" className="font-semibold text-ember">{note}</p>}
      </div>
    </section>
  )
}

const PHOTOS = [
  ['mountain', 'Misty mountain lake at sunrise'],
  ['forest', 'Sunlight through a forest stream'],
  ['coast', 'Sunset over a rocky coast'],
]

function Illustration({ latest }) {
  const [useSample, setUseSample] = useState(false)
  const src = !useSample && latest ? mediaUrl(latest) : '/samples/sample1.mp4'

  return (
    <figure className="space-y-4 text-center">
      <video key={src} src={src}
        autoPlay muted loop playsInline controls
        onError={(e) => {
          if (!useSample && latest) setUseSample(true)
          else e.currentTarget.hidden = true
        }}
        className="mx-auto aspect-video w-full max-w-2xl rounded-xl shadow-lg" />
      <div className="grid gap-4 sm:grid-cols-3">
        {PHOTOS.map(([name, alt]) => (
          <img key={name} src={`/showcase/${name}.jpg`} alt={alt}
            className="aspect-video w-full rounded-xl object-cover shadow-lg" />
        ))}
      </div>
      <figcaption>Your idea becomes scenes and a voiceover, then an MP4.</figcaption>
    </figure>
  )
}

export default function Dashboard({ user }) {
  const page = useLocation().pathname.split('/')[1]
  const navigate = useNavigate()
  const [topic, setTopic] = useState('')
  const [count, setCount] = useState(4)
  const [voices, setVoices] = useState({})
  const [voice, setVoice] = useState('en-US-AriaNeural')
  const [scenes, setScenes] = useState([])
  const [step, setStep] = useState(-1)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [video, setVideo] = useState('')
  const [history, setHistory] = useState([])
  const [historyError, setHistoryError] = useState('')
  const result = useRef(null)

  useEffect(() => {
    if (video) result.current?.scrollIntoView({ behavior: 'smooth', block: 'center' })
  }, [video])

  const loadHistory = () =>
    api('/api/history')
      .then((items) => { setHistory(items); setHistoryError('') })
      .catch((e) => setHistoryError(e.message))

  useEffect(() => {
    api('/api/voices').then(setVoices).catch(() => setError('Is the backend running?'))
    loadHistory()
  }, [])

  const update = (i, changes) =>
    setScenes((list) => list.map((s, n) => (n === i ? { ...s, ...changes } : s)))

  async function preview(i, visual_prompt) {
    update(i, { loading: true })
    try {
      const { image_url } = await api('/api/preview', { visual_prompt })
      update(i, { image: image_url, stale: false, loading: false })
    } catch (e) {
      update(i, { loading: false })
      setError(e.message)
    }
  }

  async function task(work) {
    setBusy(true)
    setError('')
    setMessage('')
    try {
      await work()
    } catch (e) {
      setError(e.message)
    }
    setBusy(false)
  }

  const createStoryboard = () => task(async () => {
    setVideo('')
    setScenes([])
    setStep(0)
    const result = await api('/api/storyboard', { topic, scene_count: count })
    setScenes(result)
    setStep(1)
    for (let i = 0; i < result.length; i++) await preview(i, result[i].visual_prompt)
  })

  const renderVideo = () => task(async () => {
    setVideo('')
    setStep(1)
    const { job_id } = await api('/api/render', { scenes, voice, topic })
    let failures = 0
    while (true) {
      try {
        const job = await api(`/api/jobs/${job_id}`)
        failures = 0
        setMessage(job.message)
        if (job.status === 'error') throw new Error(job.message)
        if (job.status === 'rendering') setStep(2)
        if (job.status === 'done') {
          setStep(3)
          setVideo(job.video_url)
          if (job.warning) setError(job.warning)
          await loadHistory()
          return
        }
      } catch (e) {
        failures += 1
        // Do not retry permanent job/client errors (4xx or explicit job errors)
        if (failures >= 5 || (e.message && !e.message.includes('fetch') && !e.message.includes('(5'))) {
          throw e
        }
      }
      await new Promise((r) => setTimeout(r, 2500))
    }
  })

  function reuse(item) {
    setTopic(item.topic)
    setVoice(item.voice)
    setCount(item.scenes.length)
    setScenes(item.scenes)
    setVideo(item.video_url)
    setStep(3)
    setError('')
    navigate('/dashboard')
  }

  const working = busy || scenes.some((s) => s.loading)

  if (!['dashboard', 'history', 'samples', 'profile'].includes(page)) {
    return <Navigate to="/dashboard" replace />
  }

  return (
    <div className="min-h-screen bg-peach font-body text-sm text-cocoa">
      <div hidden={page !== 'dashboard'}>
        <div className="bg-flame">
          <section className="mx-auto max-w-4xl space-y-4 px-6 py-6">
            <h1 className="font-display text-2xl font-extrabold">What is your video about?</h1>
            <textarea className={field} rows="2" maxLength="300" value={topic} aria-label="Video topic"
              placeholder="Why octopuses have three hearts" onChange={(e) => setTopic(e.target.value)} />
            <div className="flex flex-wrap gap-3">
              <select className={select} value={count} aria-label="Scene count"
                onChange={(e) => setCount(Number(e.target.value))}>
                {[3, 4, 5].map((n) => <option key={n} value={n}>{n} scenes</option>)}
              </select>
              <select className={select} value={voice} aria-label="Narrator voice"
                onChange={(e) => setVoice(e.target.value)}>
                {Object.entries(voices).map(([name, id]) => <option key={id} value={id}>{name}</option>)}
              </select>
              <button className={button} disabled={working || topic.trim().length < 3}
                onClick={createStoryboard}>Generate storyboard</button>
            </div>
          </section>
        </div>

        <main className="mx-auto max-w-4xl space-y-6 px-6 py-6">
          {step >= 0 && (
            <ol className="grid gap-3 sm:grid-cols-3">
              {STEPS.map((label, i) => (
                <li key={label} className={`border-t-4 pt-2 text-sm font-semibold ${i < step ? 'border-cocoa' : i === step ? 'border-flame' : 'border-cocoa/15 text-cocoa/50'}`}>
                  {i < step ? '✓ ' : `${i + 1}. `}{label}
                </li>
              ))}
            </ol>
          )}
          {!busy && scenes.length === 0 && <Illustration latest={history[0]?.video_url} />}
          {busy && step === 0 && (
            <div className="space-y-4">
              <p role="status" className="flex items-center gap-3 font-semibold">
                <Spinner /> Writing your script...
              </p>
              {Array.from({ length: count }, (_, i) => (
                <div key={i} aria-hidden="true" className="grid animate-pulse gap-4 md:grid-cols-2">
                  <div className="space-y-3">
                    <div className="h-5 w-24 rounded bg-cocoa/10" />
                    <div className="h-20 rounded-lg bg-cocoa/10" />
                  </div>
                  <div className="aspect-video rounded-lg bg-cocoa/10" />
                </div>
              ))}
            </div>
          )}
          {busy && message && <p>{message}</p>}
          {error && <p role="alert" className="rounded-lg bg-white p-3 font-semibold text-ember">{error}</p>}

          {scenes.map((s, i) => (
            <article key={s.scene_number} className="grid gap-4 border-b border-cocoa/15 pb-8 md:grid-cols-2">
              <div className="space-y-3">
                <h2 className={heading}>Scene {s.scene_number}</h2>
                <label className="block text-sm">Narration
                  <textarea className={field} rows="3" value={s.narration} disabled={working}
                    onChange={(e) => update(i, { narration: e.target.value })} />
                </label>
                <label className="block text-sm">Visual prompt
                  <textarea className={field} rows="4" value={s.visual_prompt} disabled={working}
                    onChange={(e) => update(i, { visual_prompt: e.target.value, stale: true })} />
                </label>
              </div>
              <div className="space-y-2">
                {s.image
                  ? <img src={mediaUrl(s.image)} alt={`Scene ${s.scene_number}`}
                    className={`aspect-video w-full rounded-lg object-cover ${s.stale ? 'opacity-40' : ''}`} />
                  : <div className="flex aspect-video items-center justify-center rounded-lg bg-apricot/40">
                    {s.loading ? <span className="flex items-center gap-3"><Spinner /> Creating image...</span> : 'No preview'}
                  </div>}
                <button className="font-semibold text-ember underline disabled:opacity-40" disabled={working}
                  onClick={() => { setError(''); preview(i, s.visual_prompt) }}>
                  Refresh preview
                </button>
              </div>
            </article>
          ))}

          {scenes.length > 0 && (
            <div className="space-y-2">
              <button className={button} disabled={working} onClick={renderVideo}>
                {busy ? 'Working...' : 'Render video'}
              </button>
              {busy && <p role="status" className="flex items-center gap-3"><Spinner /> {message || 'Working...'}</p>}
              {error && <p className="font-semibold text-ember">{error}</p>}
            </div>
          )}

          {video && (
            <section ref={result} className="space-y-3">
              <h2 className={heading}>Your video is ready</h2>
              <video src={mediaUrl(video)} poster={mediaUrl(scenes[0]?.image)} controls className="w-full rounded-lg" />
              <a href={mediaUrl(video)} download className={`${button} inline-block`}>Download MP4</a>
            </section>
          )}

        </main>
      </div>

      <main className="mx-auto max-w-4xl px-6 py-6" hidden={page === 'dashboard'}>
        {page === 'history' && (
          <section className="space-y-3">
            <h2 className={heading}>Your history</h2>
            {historyError && <p className="text-ember">{historyError}</p>}
            {!historyError && history.length === 0 && <p>Render a video and it will appear here.</p>}
            <div className="grid gap-5 sm:grid-cols-2">
              {history.map((item) => (
                <div key={item.id} className="space-y-1">
                  <video src={mediaUrl(item.video_url)} poster={mediaUrl(item.scenes[0]?.image)} controls preload="none"
                    className="aspect-video w-full rounded-lg object-cover" />
                  <p className="font-semibold">{item.topic || 'Untitled video'}</p>
                  <p className="text-sm">{new Date(item.created_at).toLocaleString()}</p>
                  <button className="mr-4 font-semibold text-ember underline disabled:opacity-40"
                    disabled={working} onClick={() => reuse(item)}>Edit again</button>
                  <a href={mediaUrl(item.video_url)} download className="font-semibold text-ember underline">Download</a>
                </div>
              ))}
            </div>
          </section>

        )}

        {page === 'samples' && (
          <section className="space-y-3">
            <h2 className={heading}>Sample gallery</h2>
            <div className="grid gap-5 sm:grid-cols-3">
              {history.map((item) => (
                <figure key={item.id} className="space-y-1">
                  <video src={mediaUrl(item.video_url)} poster={mediaUrl(item.scenes[0]?.image)} controls preload="none"
                    className="aspect-video w-full rounded-lg object-cover" />
                  <figcaption className="font-semibold">{item.topic || 'Untitled video'}</figcaption>
                </figure>
              ))}
              {SAMPLES.map((src) => (
                <video key={src} src={`${src}#t=1`} controls preload="metadata"
                  onError={(e) => { e.currentTarget.hidden = true }}
                  className="aspect-video w-full self-start rounded-lg object-cover" />
              ))}
            </div>
          </section>

        )}

        {page === 'profile' && <Profile user={user} history={history} />}
      </main>
    </div>
  )
}