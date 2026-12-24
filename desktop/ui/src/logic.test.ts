import { describe, it, expect } from 'vitest'
import { encode, wakePhrase } from './sound'
import { active, type Job } from './data'
import { trace } from './Telemetry'
import { Interruption } from './interrupt'
import { Turn, endPhrase, unclear } from './turn'
describe('Voice', () => {
  it('ignores idle silence and isolated clicks', () => {
    const turn = new Turn()
    const quiet = new Float32Array(128)
    turn.push(new Float32Array(128).fill(0.2))
    for (let n = 0; n < 3000; n++) expect(turn.push(quiet)).toBe(false)
    expect(turn.hasSpeech).toBe(false)
  })
  it('keeps short pauses and ends after sustained silence', () => {
    const turn = new Turn()
    const quiet = new Float32Array(128)
    const chunks: Float32Array[] = []
    for (let n = 0; n < 300; n++) {
      const chunk = n < 160 || (n >= 200 && n < 238) ? quiet : new Float32Array(128).fill(0.14)
      chunks.push(chunk)
      expect(turn.push(chunk)).toBe(false)
    }
    expect(turn.hasSpeech).toBe(true)
    expect(turn.trim(chunks).length).toBeLessThan(chunks.length)
    for (let i = 0; i < 69; i++) expect(turn.push(quiet)).toBe(false)
    expect(turn.push(quiet)).toBe(true)
  })
  it('filters common phantom transcripts and allows natural phrases', () => {
    expect(unclear('İyi seyirler.')).toBe(true)
    expect(unclear('İyi seyirler ne demek?')).toBe(false)
    expect(unclear('Merhaba.')).toBe(false)
  })
  it('requires sustained speech for an interruption and retains onset', () => {
    const detector = new Interruption()
    const loud = new Float32Array(128).fill(0.1)
    expect(detector.push(loud)).toBeUndefined()
    for (let i = 0; i < 60; i++) detector.push(new Float32Array(128))
    for (let i = 0; i < 27; i++) expect(detector.push(loud)).toBeUndefined()
    expect(detector.push(loud)?.length).toBe(56)
  })
  it('stops a call only on the explicit end phrase', () => {
    expect(endPhrase('Jarvis, sesli sohbeti bitir.')).toBe(true)
    expect(endPhrase('Stop listening')).toBe(true)
    expect(endPhrase('Sohbeti bitir ne demek?')).toBe(false)
  })
  it('requires a wake word', () => {
    expect(wakePhrase('Hey Jarvis, saat kaç?')).toBe('saat kaç?')
    expect(wakePhrase('Jarvis')).toBe('')
    expect(wakePhrase('Merhaba')).toBeUndefined()
  })
  it('encodes mono WAV', async () => {
    const data = new DataView(await encode([new Float32Array([0, 0.5, -1])]).arrayBuffer())
    expect(data.getUint32(24, true)).toBe(16000)
    expect(data.getUint32(40, true)).toBe(6)
    expect(data.getInt16(48, true)).toBe(-32767)
  })
})
it('maps telemetry values without seeded measurements', () => {
  expect(trace([0, 100])).toBe('0,41 210,3')
  expect(trace([0])).not.toContain('NaN')
})
it('keeps approvals visible', () => {
  expect(active({ status: 'approval' } as Job)).toBe(true)
  expect(active({ status: 'done' } as Job)).toBe(false)
})
