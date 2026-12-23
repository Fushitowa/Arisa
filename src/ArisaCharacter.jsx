import { useEffect, useState } from 'react'
import { EXPRESSIONS } from './voice/expressions.js'
export { inferArisaEmotion, expressionForEmotionalState } from './voice/expressions.js'

export default function ArisaCharacter({ state = 'idle', emotion = 'ai-mode', analyser = null }) {
  const [audioLevel, setAudioLevel] = useState(0)

  useEffect(() => {
    if (!analyser || !['listening', 'speaking'].includes(state)) {
      setAudioLevel(0)
      return
    }
    let frame
    let lastUpdate = 0
    let envelope = 0
    const data = new Float32Array(analyser.fftSize)
    const update = now => {
      frame = requestAnimationFrame(update)
      if (now - lastUpdate < 32) return
      lastUpdate = now
      analyser.getFloatTimeDomainData(data)
      let sum = 0
      for (const sample of data) sum += sample * sample
      const target = Math.min(1, Math.max(0, Math.sqrt(sum / data.length) * 7 - 0.025))
      envelope += (target - envelope) * (target > envelope ? 0.7 : 0.3)
      setAudioLevel(envelope)
    }
    frame = requestAnimationFrame(update)
    return () => cancelAnimationFrame(frame)
  }, [analyser, state])

  const expression = state === 'thinking' ? 'thinking' : state === 'listening' ? 'listening'
    : state === 'speaking' && EXPRESSIONS[emotion] ? emotion : 'ai-mode'

  return (
    <div
      className={`arisa-character character-${state} expression-${expression}`}
      style={{ '--audio-level': audioLevel, '--audio-scale': 1 + audioLevel * 0.035 }}
      role="img"
      aria-label={`Arisa ${state === 'speaking' ? `is speaking with a ${expression} expression` : state}`}
    >
      <span className="character-aura" aria-hidden="true" />
      <span className="character-sound-rings" aria-hidden="true"><i /><i /><i /></span>
      <img key={expression} src={EXPRESSIONS[expression]} alt="" draggable="false" />
      {state === 'speaking' && <span className="character-voice-bars" aria-hidden="true"><i /><i /><i /><i /><i /></span>}
    </div>
  )
}
