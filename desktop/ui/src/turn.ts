// AudioWorklet delivers mono samples at 16 kHz. Time is measured in samples,
// so dropped animation frames cannot cut a sentence short.
export class Turn {
  private total = 0
  private last = 0
  private voiced = 0
  private consecutive = 0
  private floor = 0.003
  private start = 0
  push(frame: Float32Array) {
    let energy = 0
    for (const x of frame) energy += x * x
    const rms = Math.sqrt(energy / frame.length)
    this.total += frame.length
    if (rms > Math.max(0.009, this.floor * 3)) {
      if (!this.consecutive && !this.voiced) this.start = this.total - frame.length
      this.consecutive += frame.length
      if (this.consecutive > 480 || this.voiced) {
        this.last = this.total
        this.voiced += frame.length
      }
    } else {
      this.consecutive = 0
      if (!this.voiced) this.floor = this.floor * 0.97 + rms * 0.03
    }
    if (!this.hasSpeech && this.total - this.last > 8000) this.voiced = 0
    return this.hasSpeech && this.total - this.last >= 8960
  }
  get hasSpeech() {
    return this.voiced >= 3200
  }
  // Retain 350 ms before the onset. Long pauses before speaking stay local.
  trim(chunks: Float32Array[]) {
    let offset = Math.max(0, this.start - 5600)
    let i = 0
    while (i < chunks.length && chunks[i].length <= offset) offset -= chunks[i++].length
    return chunks.slice(i)
  }
}

export function unclear(text: string) {
  const value = text
    .toLocaleLowerCase('tr')
    .replace(/[.,!?]/g, '')
    .trim()
  return (
    !value ||
    /^(?:i̇?yi seyirler|altyaz[ıi](?: m k)?|izlediğiniz için teşekkürler|thanks for watching|abone olmayı unutmayın|müzik sesi|♪+)$/.test(
      value,
    )
  )
}

export function endPhrase(text: string) {
  return /^(?:(?:hey )?jarvis[ ,]+)?(?:(?:sesli )?(?:sohbeti|görüşmeyi|konuşmayı) (?:bitir|sonlandır|kapat)|dinlemeyi bırak|stop listening|end (?:the )?(?:call|conversation))$/i.test(
    text.trim().replace(/[.!?]+$/, ''),
  )
}
