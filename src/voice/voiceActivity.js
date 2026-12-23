// Frame-based speech endpoint detection. Times are monotonic milliseconds.
export function rmsLevel(samples) {
  if (!samples.length) return 0
  let sum = 0
  for (const sample of samples) sum += sample * sample
  return Math.sqrt(sum / samples.length)
}

export class VoiceActivityDetector {
  constructor({ calibrationMs = 300, startMs = 120, minSilenceMs = 400, maxSilenceMs = 750 } = {}) {
    Object.assign(this, { calibrationMs, startMs, minSilenceMs, maxSilenceMs })
    this.startedAt = null
    this.candidateAt = null
    this.silenceAt = null
    this.noiseFloor = 0.003
    this.speechLevel = 0
    this.heardSpeech = false
    this.samples = []
  }

  update(level, now) {
    if (!Number.isFinite(level) || level < 0) return 'waiting'
    this.startedAt ??= now
    if (!this.heardSpeech) {
      // Avoid teaching the noise estimator that an immediate utterance is room noise.
      if (level < Math.max(0.012, this.noiseFloor * 2.2)) {
        this.samples.push(level)
        if (this.samples.length > 90) this.samples.shift()
        const ordered = [...this.samples].sort((a, b) => a - b)
        this.noiseFloor = Math.max(0.001, ordered[Math.floor((ordered.length - 1) * 0.2)])
      }
      const threshold = Math.max(0.006, this.noiseFloor * 1.65)
      if (level >= threshold) {
        this.candidateAt ??= now
        if (now - this.startedAt >= this.calibrationMs && now - this.candidateAt >= this.startMs) {
          this.heardSpeech = true
          this.speechLevel = level
          return 'speech-start'
        }
      } else this.candidateAt = null
      return 'waiting'
    }
    const silenceThreshold = Math.max(0.004, this.noiseFloor * 1.3, this.speechLevel * 0.22)
    if (level < silenceThreshold) {
      this.silenceAt ??= now
      const hangover = Math.min(this.maxSilenceMs, Math.max(this.minSilenceMs, this.noiseFloor * 45000))
      if (now - this.silenceAt >= hangover) return 'speech-end'
    } else {
      this.silenceAt = null
      this.speechLevel = this.speechLevel * 0.9 + level * 0.1
    }
    return 'speech'
  }
}

export function createFilteredRecordingStream(context, source, fallback) {
  try {
    const highPass = context.createBiquadFilter()
    highPass.type = 'highpass'
    highPass.frequency.value = 85
    highPass.Q.value = 0.7
    const compressor = context.createDynamicsCompressor()
    compressor.threshold.value = -24
    compressor.knee.value = 18
    compressor.ratio.value = 2
    compressor.attack.value = 0.01
    compressor.release.value = 0.18
    const destination = context.createMediaStreamDestination()
    source.connect(highPass)
    highPass.connect(compressor)
    compressor.connect(destination)
    return destination.stream
  } catch {
    return fallback
  }
}

// Avoid treating the assistant's own playback as a new utterance.
export function resemblesPlayback(transcript, playback) {
  const words = value => new Set((value.toLowerCase().match(/[a-z0-9]+/g) || []).filter(w => w.length > 2))
  const heard = words(transcript), spoken = words(playback)
  if (!heard.size || !spoken.size) return false
  const overlap = [...heard].filter(word => spoken.has(word)).length
  return overlap / heard.size >= 0.7
}
