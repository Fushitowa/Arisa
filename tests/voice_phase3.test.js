import test from 'node:test'
import assert from 'node:assert/strict'
import { VoiceActivityDetector, rmsLevel, resemblesPlayback, createFilteredRecordingStream } from '../src/voice/voiceActivity.js'
import { inferArisaEmotion, expressionForEmotionalState, EXPRESSIONS } from '../src/voice/expressions.js'
import { speechEmotion, systemDelivery } from '../src/voice/speechDelivery.js'

test('speech detector arms on sustained speech and ends after a pause', () => {
  const vad = new VoiceActivityDetector()
  for (let t = 0; t <= 400; t += 20) vad.update(0.002, t)
  let state
  for (let t = 420; t <= 620; t += 20) state = vad.update(0.03, t)
  assert.equal(state, 'speech')
  assert.equal(vad.heardSpeech, true)
  assert.notEqual(vad.update(0.002, 640), 'speech-end')
  assert.equal(vad.update(0.002, 1500), 'speech-end')
})

test('room noise and brief clicks do not end a turn', () => {
  const vad = new VoiceActivityDetector()
  for (let t = 0; t < 1000; t += 20) vad.update(0.008, t)
  vad.update(0.08, 1000)
  vad.update(0.008, 1020)
  assert.equal(vad.heardSpeech, false)
  assert.equal(rmsLevel(new Float32Array([1, -1])), 1)
  assert.equal(createFilteredRecordingStream({}, {}, 'original'), 'original')
})

test('contextual expressions and delivery stay bounded', () => {
  assert.equal(inferArisaEmotion('Let me check the details.'), 'focused')
  assert.ok(EXPRESSIONS.focused)
  assert.equal(expressionForEmotionalState('concerned'), 'worried')
  assert.equal(speechEmotion('neutral', 'excited'), 'excited')
  assert.equal(speechEmotion('sad', 'happy'), 'sad')
  assert.ok(systemDelivery('sad').rate < systemDelivery('happy').rate)
  assert.equal(resemblesPlayback('the next step is ready', 'The next step is ready.'), true)
  assert.equal(resemblesPlayback('please explain the weather', 'The next step is ready.'), false)
})
