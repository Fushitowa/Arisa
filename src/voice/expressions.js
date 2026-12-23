const EXPRESSION_NAMES = [
  'happy', 'sad', 'angry', 'surprised', 'excited', 'flustered', 'confused',
  'thinking', 'tired', 'shy', 'pouting', 'ai-mode', 'worried', 'doubtful', 'love',
]
const EXPRESSION_VARIANTS = {
  listening: 'ai-mode', focused: 'thinking', relieved: 'happy',
  encouraging: 'happy', reflective: 'thinking', uncertain: 'doubtful',
}
export const EXPRESSIONS = Object.fromEntries([
  ...EXPRESSION_NAMES.map(name => [name, `/characters/arisa/expressions/${name}.png`]),
  ...Object.entries(EXPRESSION_VARIANTS).map(([name, art]) => [name, `/characters/arisa/expressions/${art}.png`]),
])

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

// Additional conversational cues reuse the existing expression artwork.
const CONTEXT_CUES = [
  [/^(that worked|it worked|we did it|all done|successfully completed)\b/, 'excited'],
  [/^(good question|let me check|let me work through|one moment)\b/, 'focused'],
  [/^(i can't verify|i cannot verify|i'm uncertain|i don't have enough information)\b/, 'uncertain'],
  [/^(could you clarify|can you clarify|which one did you mean)\b/, 'confused'],
  [/^(let's take it step by step|we can work through|there's a way forward)\b/, 'encouraging'],
  [/^(glad that helped|that's resolved|good, that fixed it)\b/, 'relieved'],
  [/^(on reflection|another way to look at it|let's consider)\b/, 'reflective'],
]

export function inferArisaEmotion(text = '') {
  const tone = text.match(/^\s*\[Tone:\s*([^\]]+)\]/i)?.[1]?.trim().toLowerCase()
  if (TONE_EXPRESSIONS[tone]) return TONE_EXPRESSIONS[tone]
  if (EXPRESSIONS[tone]) return tone

  // Look for clear response cues. Mentioning an emotion in an explanation
  // does not mean Arisa should display that emotion.
  const value = text.trim().toLowerCase().replace(/[’‘]/g, "'")
  for (const [pattern, expression] of CONTEXT_CUES) if (pattern.test(value)) return expression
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

