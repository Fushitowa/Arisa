export function systemDelivery(emotion = '') {
  const profiles = {
    happy: [0.98, 1.02], excited: [1.02, 1.04], annoyed: [0.93, 0.95],
    angry: [0.91, 0.94], disappointed: [0.9, 0.94], sad: [0.89, 0.93],
    concerned: [0.91, 0.95], thinking: [0.91, 0.96],
  }
  const [rate, pitch] = profiles[emotion] || [0.94, 0.96]
  return { rate, pitch }
}

export function speechEmotion(state, inferred = 'ai-mode') {
  if (['happy', 'annoyed', 'angry', 'disappointed', 'sad', 'concerned'].includes(state)) return state
  return ({ happy: 'happy', excited: 'excited', worried: 'concerned', thinking: 'thinking', sad: 'sad' })[inferred] || 'neutral'
}
