// Buffer only enough audio to avoid gaps between IPC frames.
export class PcmPlayer {
  private next = 0
  private playing = 0
  private finished = false
  private stopped = false
  private gain: GainNode
  constructor(
    private ctx: AudioContext,
    private start: (node: AudioNode) => void,
    private done: () => void,
  ) {
    this.gain = ctx.createGain()
    this.gain.connect(ctx.destination)
  }
  push(encoded: string, rate: number) {
    if (this.stopped) return
    const bytes = Uint8Array.from(atob(encoded), (c) => c.charCodeAt(0))
    if (!bytes.length || bytes.length % 2 || rate < 8000 || rate > 96000)
      throw Error('Geçersiz ses akışı.')
    const data = new DataView(bytes.buffer)
    const buffer = this.ctx.createBuffer(1, bytes.length / 2, rate)
    const channel = buffer.getChannelData(0)
    for (let i = 0; i < channel.length; i++) channel[i] = data.getInt16(i * 2, true) / 32768
    const source = this.ctx.createBufferSource()
    source.buffer = buffer
    source.connect(this.gain)
    if (!this.next) this.start(this.gain)
    this.next = Math.max(this.next, this.ctx.currentTime + 0.035)
    this.playing++
    source.onended = () => {
      this.playing--
      source.disconnect()
      if (!this.stopped && this.finished && !this.playing) this.done()
    }
    source.start(this.next)
    this.next += buffer.duration
  }
  end() {
    if (!this.next) throw Error('Ses akışı alınamadı.')
    this.finished = true
    if (!this.stopped && !this.playing) this.done()
  }
  stop() {
    this.stopped = true
    this.gain.disconnect()
  }
}
