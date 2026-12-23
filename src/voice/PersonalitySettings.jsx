import { useEffect, useState } from 'react'

export default function PersonalitySettings() {
  const [config, setConfig] = useState(null)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  useEffect(() => {
    let active = true
    fetch('/api/personality').then(r => {
      if (!r.ok) throw new Error('Could not load personality settings.')
      return r.json()
    }).then(data => { if (active) setConfig(data) }).catch(e => { if (active) setError(e.message) })
    return () => { active = false }
  }, [])
  async function save(style) {
    setSaving(true)
    setError('')
    try {
      const response = await fetch('/api/personality', {
        method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ style }),
      })
      if (!response.ok) throw new Error('Could not save conversation style.')
      setConfig(await response.json())
    } catch (e) { setError(e.message) }
    finally { setSaving(false) }
  }
  return <div className="settings-card model-setting-card">
    <div className="model-setting-copy"><strong>Conversation style</strong>
      <p>Applies to both text and voice. {config?.styles?.[config.style] || ''}</p>
      {error && <p role="alert">{error}</p>}
    </div>
    <select className="model-select" aria-label="Conversation style" value={config?.style || ''}
      disabled={!config || saving} onChange={e => void save(e.target.value)}>
      {!config && <option value="">Loading style…</option>}
      {Object.keys(config?.styles || {}).map(style => <option key={style} value={style}>{style[0].toUpperCase() + style.slice(1)}</option>)}
    </select>
  </div>
}
