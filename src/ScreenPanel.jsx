import { useEffect, useState } from 'react'
import { Monitor, X } from 'lucide-react'
import ArisaCharacter from './ArisaCharacter.jsx'

export default function ScreenPanel() {
  const [state, setState] = useState(null)
  const [settings, setSettings] = useState(null)
  const [preview, setPreview] = useState(null)
  const [description, setDescription] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  useEffect(() => {
    const unsubscribe = window.arisaDesktop?.onScreenPanel?.(setState)
    window.arisaDesktop?.getScreenPanel?.().then(value => { if (value) setState(value) }).catch(() => {})
    window.arisaDesktop?.getComputerSettings?.().then(setSettings).catch(() => {})
    return unsubscribe
  }, [])
  const capture = async () => {
    setBusy(true); setError(''); setDescription('')
    try {
      if (!await window.arisaDesktop.prepareScreenCapture()) throw new Error('Could not prepare the screen view.')
      const response = await fetch('/api/computer/screenshot-preview', {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Arisa-Computer-Token': settings.sessionToken },
        body: JSON.stringify({ monitor_index: 0 }),
      })
      const data = await response.json()
      if (!response.ok || !data.image_data_url) throw new Error(data.detail || 'Could not capture the screen.')
      setPreview(data)
    } catch (e) { setError(e.message) }
    finally { window.arisaDesktop?.restoreScreenPanel?.(); setBusy(false) }
  }
  const analyze = async () => {
    setBusy(true); setError('')
    try {
      const response = await fetch('/api/computer/screenshot-share', {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Arisa-Computer-Token': settings.sessionToken },
        body: JSON.stringify({ image_data_url: preview.image_data_url, approved: true, captured_window: preview.active_window || '',
          screen_width: preview.screen?.width || null, screen_height: preview.screen?.height || null }),
      })
      const data = await response.json()
      if (!response.ok || !data.description) throw new Error(data.detail || 'Could not analyze the screen.')
      setDescription(data.description)
      window.arisaDesktop?.speakScreenResult?.(data.description)
    } catch (e) { setError(e.message) }
    finally { setBusy(false) }
  }
  const review = state?.mode === 'review'
  const characterState = ['listening', 'thinking', 'speaking'].includes(state?.status) ? state.status : busy ? 'thinking' : 'idle'
  return <main className="screen-panel">
    <header><div className="screen-panel-avatar"><ArisaCharacter state={characterState} emotion={characterState === 'thinking' ? 'thinking' : 'ai-mode'}/></div><div><strong>Arisa</strong><small>{state?.status === 'speaking' ? 'Speaking' : state?.status === 'thinking' || state?.status === 'Analyzing' ? 'Looking at your screen' : state?.status === 'listening' ? 'Listening' : review ? 'Screen review' : 'Ready'}</small></div>
      <button type="button" aria-label="Close screen view" onClick={() => window.arisaDesktop?.closeScreenPanel?.()}><X size={17}/></button>
    </header>
    {review ? <>
      <p>Capture a preview, then approve it to send it for analysis and spoken playback.</p>
      {preview?.image_data_url && <img src={preview.image_data_url} alt="Local screenshot preview"/>}
      {!settings?.enabled || !settings?.screenVision ? <p>Enable computer interaction and screenshot sharing in Arisa first.</p> : <div className="screen-panel-actions">
        <button disabled={busy} onClick={capture}>{busy ? 'Working…' : preview ? 'Capture again' : 'Capture preview'}</button>
        {preview && <button disabled={busy || !!description} onClick={analyze}>Approve and analyze</button>}
      </div>}
      {error && <p role="alert">{error}</p>}
      {description && <section aria-live="polite"><small>Analysis</small><p>{description}</p></section>}
    </> : <>
      {state?.image_data_url && <img src={state.image_data_url} alt="Screen captured for this request"/>}
      <section aria-live="polite"><small>{state?.active_window || 'Screen'}</small><p>{state?.description || 'Arisa is checking the captured screen.'}</p></section>
    </>}
  </main>
}
