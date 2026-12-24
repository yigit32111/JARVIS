import pcm from './pcm.js?raw'
import { encode } from './sound'
import { Turn } from './turn'

type Meter = (ctx: AudioContext, src: AudioNode) => () => void
export async function record(
  stream: MediaStream,
  signal: AbortSignal,
  handsFree: boolean,
  meter: Meter,
  ready: (finish: () => void) => void,
  prefix: Float32Array[] = [],
) {
  const track = stream.getAudioTracks()[0]
  if (!track || track.readyState === 'ended') throw Error('Mikrofon bağlantısı kesildi.')
  let close: (() => void) | undefined
  try {
    signal.throwIfAborted()
    const ctx = new AudioContext({ sampleRate: 16000 })
    close = () => void ctx.close()
    await ctx.resume()
    signal.throwIfAborted()
    const url = URL.createObjectURL(new Blob([pcm], { type: 'text/javascript' }))
    try {
      await ctx.audioWorklet.addModule(url)
    } finally {
      URL.revokeObjectURL(url)
    }
    signal.throwIfAborted()
    track.enabled = true
    const src = ctx.createMediaStreamSource(stream)
    const rec = new AudioWorkletNode(ctx, 'pcm')
    const chunks = [...prefix]
    const turn = new Turn()
    for (const frame of prefix) turn.push(frame)
    close = meter(ctx, src)
    src.connect(rec)
    rec.connect(ctx.destination)
    await new Promise<void>((resolve, reject) => {
      const timer = window.setTimeout(() => finish(), 29000)
      const abort = () => finish(signal.reason)
      function finish(error?: unknown) {
        clearTimeout(timer)
        signal.removeEventListener('abort', abort)
        rec.port.onmessage = null
        rec.disconnect()
        if (error) reject(error)
        else resolve()
      }
      signal.addEventListener('abort', abort, { once: true })
      track.onended = () => finish(Error('Mikrofon bağlantısı kesildi.'))
      rec.port.onmessage = (event: MessageEvent<Float32Array>) => {
        chunks.push(event.data)
        if ((handsFree && turn.push(event.data)) || chunks.length >= 3650) finish()
      }
      ready(() => finish())
    })
    signal.throwIfAborted()
    if (handsFree && !turn.hasSpeech) return null
    const audio = encode(handsFree ? turn.trim(chunks) : chunks)
    if (audio.size < 3244) throw Error('Ses kaydı çok kısa.')
    return audio
  } finally {
    track.onended = null
    track.enabled = false
    if (!handsFree) track.stop()
    close?.()
  }
}
