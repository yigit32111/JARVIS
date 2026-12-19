export function encode(samples: Float32Array[]) {
  const n = samples.reduce((sum, x) => sum + x.length, 0)
  const buffer = new ArrayBuffer(44 + n * 2),
    view = new DataView(buffer)
  function ascii(at: number, s: string) {
    for (let i = 0; i < s.length; i++) view.setUint8(at + i, s.charCodeAt(i))
  }
  ascii(0, 'RIFF')
  view.setUint32(4, n * 2 + 36, true)
  ascii(8, 'WAVEfmt ')
  view.setUint32(16, 16, true)
  view.setUint16(20, 1, true)
  view.setUint16(22, 1, true)
  view.setUint32(24, 16000, true)
  view.setUint32(28, 32000, true)
  view.setUint16(32, 2, true)
  view.setUint16(34, 16, true)
  ascii(36, 'data')
  view.setUint32(40, n * 2, true)
  let p = 44
  for (const chunk of samples)
    for (const v of chunk) {
      view.setInt16(p, Math.max(-1, Math.min(1, v)) * 32767, true)
      p += 2
    }
  return new Blob([buffer], { type: 'audio/wav' })
}
export const wakePhrase = (s: string) =>
  s.match(/(?:^|\s)(?:hey\s+)?(?:jarvis|carvis|cervis)\b[,.!?\s]*(.*)$/i)?.[1]
