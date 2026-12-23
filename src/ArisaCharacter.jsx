import { useEffect, useState } from 'react'

const EXPRESSION_NAMES = [
  'happy', 'sad', 'angry', 'surprised', 'excited', 'flustered', 'confused',
  'thinking', 'tired', 'shy', 'pouting', 'ai-mode', 'worried', 'doubtful', 'love',
]
const EXPRESSIONS = Object.fromEntries(
  EXPRESSION_NAMES.map(name => [name, `/characters/arisa/expressions/${name}.png`]),
)

const TONE_EXPRESSIONS = {
  'loving & affectionate': 'love',
  'gentle encouragement': 'happy',
  playful: 'happy',
  'concerned & caring': 'worried',
  excited: 'excited',
  'calm & thoughtful': 'thinking',
}

const STATE_EXPRESSIONS = {
  happy: 'happy', annoyed: 'pouting', angry: 'angry', disappointed: 'sad',
  sad: 'sad', concerned: 'worried', surprised: 'surprised', excited: 'excited',
  confused: 'confused', thinking: 'thinking', tired: 'tired', shy: 'shy',
  flustered: 'flustered', doubtful: 'doubtful', love: 'love',
}

export function inferArisaEmotion(text = '') {
  const tone = text.match(/^\s*\[Tone:\s*([^\]]+)\]/i)?.[1]?.trim().toLowerCase()
  if (TONE_EXPRESSIONS[tone]) return TONE_EXPRESSIONS[tone]
  if (EXPRESSIONS[tone]) return tone

  // Look for clear response cues. Mentioning an emotion in an explanation
  // does not mean Arisa should display that emotion.
  const value = text.trim().toLowerCase().replace(/[’‘]/g, "'")
  if (/^(congratulations|you did it|that's wonderful news|what great news)\b/.test(value)) return 'excited'
  if (/^(i'm sorry (to hear|you're|about your)|that sounds (hard|painful|difficult)|that must be (hard|difficult))\b/.test(value)) return 'worried'
  if (/^(wow[,! ]|oh wow|what a surprise|i didn't expect that)\b/.test(value)) return 'surprised'
  if (/^(you caught me off guard|i'm a little flustered)\b/.test(value)) return 'flustered'
  if (/^(that's kind of you to say|that's sweet of you)\b/.test(value)) return 'shy'
  if (/^(thank you,? that means a lot|i appreciate your kindness)\b/.test(value)) return 'love'
  if (/^(good night|sleep well|time to get some rest)\b/.test(value)) return 'tired'
  if (/^(i'm sorry i (got|made|missed)|i made a mistake)\b/.test(value)) return 'sad'
  if (/^(i'm not sure|i'm uncertain|that seems unlikely)\b/.test(value)) return 'doubtful'
  if (/^(i don't understand|could you clarify|can you clarify|what do you mean)\b/.test(value)) return 'confused'
  if (/^(let me think|let's think|let me consider)\b/.test(value)) return 'thinking'
  if (/^(i'm glad|happy to help|you're welcome|that's great|sounds good|nice work)\b/.test(value)) return 'happy'
  return 'ai-mode'
}

export function expressionForEmotionalState(state, fallback = 'ai-mode') {
  if (state === 'happy' && ['happy', 'excited', 'shy', 'love'].includes(fallback)) return fallback
  return STATE_EXPRESSIONS[state] || (EXPRESSIONS[fallback] ? fallback : 'ai-mode')
}

export default function ArisaCharacter({ state = 'idle', emotion = 'ai-mode', analyser = null }) {
  const [audioLevel, setAudioLevel] = useState(0)

  useEffect(() => {
    if (!analyser || !['listening', 'speaking'].includes(state)) {
      setAudioLevel(0)
      return
    }
    let frame
    let lastUpdate = 0
    const data = new Uint8Array(analyser.frequencyBinCount)
    const update = now => {
      frame = requestAnimationFrame(update)
      if (now - lastUpdate < 75) return
      lastUpdate = now
      analyser.getByteFrequencyData(data)
      const limit = Math.min(data.length, 48)
      let sum = 0
      for (let i = 0; i < limit; i++) sum += data[i]
      setAudioLevel(limit ? Math.min(1, sum / limit / 100) : 0)
    }
    frame = requestAnimationFrame(update)
    return () => cancelAnimationFrame(frame)
  }, [analyser, state])

  const expression = state === 'thinking' ? 'thinking'
    : state === 'speaking' && EXPRESSIONS[emotion] ? emotion : 'ai-mode'

  return (
    <div
      className={`arisa-character character-${state} expression-${expression}`}
      style={{ '--audio-level': audioLevel, '--audio-scale': 1 + audioLevel * 0.14 }}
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
