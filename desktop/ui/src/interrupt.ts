import pcm from './pcm.js?raw'

// A short ring buffer preserves the first syllable while the assistant is talking.
export class Interruption {
  private frames: Float32Array[] = []
  private voice = 0
  push(frame: Float32Array) {
    this.frames.push(frame)
    if (this.frames.length > 56) this.frames.shift()
    let sum = 0
    for (const x of frame) sum += x * x
    const active = Math.sqrt(sum / frame.length) > 0.035
    this.voice = Math.max(0, this.voice + frame.length * (active ? 1 : -1.6))
    return this.voice >= 3520 ? this.frames.slice() : undefined
  }
}

export function watchSpeech(stream: MediaStream, onSpeech: (frames: Float32Array[]) => void) {
  const track = stream.getAudioTracks()[0]
  if (!track?.getSettings().echoCancellation) return () => {}
  const ctx = new AudioContext({ sampleRate: 16000 })
  const url = URL.createObjectURL(new Blob([pcm], { type: 'text/javascript' }))
  let active = true
  const close = () => {
    if (!active) return
    active = false
    track.enabled = false
    void ctx.close()
  }
  void Promise.all([ctx.resume(), ctx.audioWorklet.addModule(url)])
    .then(() => {
      if (!active) return
      const detector = new Interruption()
      const rec = new AudioWorkletNode(ctx, 'pcm')
      track.enabled = true
      ctx.createMediaStreamSource(stream).connect(rec)
      rec.connect(ctx.destination)
      rec.port.onmessage = (event) => {
        if (!active) return
        const frames = detector.push(event.data)
        if (frames) {
          close()
          onSpeech(frames)
        }
      }
    })
    .catch(close)
    .finally(() => URL.revokeObjectURL(url))
  return close
}
