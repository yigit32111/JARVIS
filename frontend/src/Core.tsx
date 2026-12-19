import { useEffect, useRef, type RefObject } from 'react'
type Props = {
  power: number
  busy: boolean
  level: RefObject<number>
  samples: RefObject<Float32Array>
  mute: boolean
}
const tau = Math.PI * 2
const cyan = '#51eaff'
function render(c: CanvasRenderingContext2D, now: number, p: Props) {
  const energy = p.level.current,
    t = now * (p.busy ? 1.75 : 1)
  const { cos, sin, PI } = Math
  c.clearRect(-300, -300, 600, 600)
  function arc(r: number, color: string, width: number, start = 0, end = tau) {
    c.beginPath()
    c.arc(0, 0, r, start, end)
    c.lineWidth = width
    c.strokeStyle = color
    c.stroke()
  }
  function glow(r: number, colors: string[]) {
    const g = c.createRadialGradient(0, 0, 0, 0, 0, r)
    colors.forEach((col, i) => g.addColorStop(i / (colors.length - 1), col))
    c.fillStyle = g
    c.fillRect(-r, -r, 2 * r, 2 * r)
  }
  c.globalCompositeOperation = 'source-over'
  glow(288, ['#0085ff44', '#0072ff26', '#007aff08', '#002b6000'])
  c.save()
  for (let i = 0; i < 240; i++) {
    c.rotate(tau / 240)
    const major = i % 10 === 0
    c.fillStyle = major ? '#74dfffaa' : '#2c7d9d88'
    c.fillRect(-0.55, 249, major ? 1.5 : 1, major ? 11 : i % 2 ? 3 : 6)
  }
  for (const r of [199, 211, 235, 245, 272]) arc(r, '#3283b55a', 0.8)
  for (let i = 0; i < 4; i++) {
    c.rotate(PI / 2)
    arc(244, '#4dbfe8ab', 1.6, 0.14, 1.15)
    arc(238, '#69daff', 2.6, 0.42, 0.73)
    arc(228, '#155382', 5, 0.22, 1.36)
    arc(227, '#248abe', 2, 0.23, 0.42)
    c.fillStyle = cyan
    c.beginPath()
    c.moveTo(264, 0)
    c.lineTo(273, -4)
    c.lineTo(273, 4)
    c.fill()
    c.fillRect(276, -0.6, 15, 1.2)
    for (let n = 0; n < 5; n++) arc(217, '#63e5ffb0', 3, 0.65 + n * 0.06, 0.69 + n * 0.06)
  }
  c.rotate(-t * 0.1)
  for (let i = 0; i < 3; i++) {
    c.rotate(tau / 3)
    arc(204, '#38c8ff88', 1.4, 0.06, 1.65)
    arc(204, cyan, 2.7, 0.08, 0.52)
    arc(194, '#50ceff44', 7, 0.05, 1.32)
    c.fillStyle = '#8af5ff'
    c.fillRect(201, -2, 6, 4)
  }
  c.restore()
  c.save()
  c.rotate(t * 0.15)
  c.setLineDash([1, 5])
  arc(185, '#6df7ffbb', 4)
  c.setLineDash([])
  arc(185, '#5bf6ff', 3, 0, (tau * p.power) / 100)
  c.restore()
  c.globalCompositeOperation = 'lighter'
  const scale = 1 + energy * 0.1 + sin(t * 1.6) * 0.018
  c.save()
  c.scale(scale, scale)
  glow(188, ['#d9ffff', '#228dff75', '#005dff48', '#0069ef50', '#009fff05'])
  // Tilt a field of luminous, rippling latitude lines into a hollow sphere.
  c.save()
  c.rotate(-0.36 + sin(t * 0.25) * 0.13)
  for (let j = 0; j <= 88; j++) {
    const a = (j / 88) * PI,
      r = sin(a) * 153,
      z = cos(a) * 153
    const twist = sin(a * 4 + t * 0.6) * 0.38
    c.beginPath()
    for (let k = 0; k <= 132; k++) {
      const b = (k / 132) * tau
      const wave = sin(b * 3 + t + a * 5) * 9 + cos(b * 5 - a * 4 - t * 0.8) * 4
      const x = (r + wave * sin(a)) * cos(b + twist)
      const y = z * 0.84 + (r + wave) * sin(b + twist) * 0.54 + sin(b * 2 + t + a * 4) * sin(a) * 13
      if (k === 0) c.moveTo(x, y)
      else c.lineTo(x, y)
    }
    c.strokeStyle = j % 4 ? '#008eff51' : '#20dfff8a'
    c.lineWidth = j % 4 ? 0.65 : 1.1
    c.stroke()
  }
  c.restore()
  // Deterministic particles projected in 3D around the live core.
  c.fillStyle = '#80eaff'
  for (let i = 1; i < 2050; i++) {
    const z = i / 1025 - 1,
      a = i * 2.39996 + t * 0.12,
      r = Math.sqrt(1 - z * z)
    const radius = 147 + sin(i * 12.13 + t) * 12 + sin(i * 18.87) * 6
    const x = r * cos(a),
      y = r * sin(a) * 0.78 + z * 0.626
    c.globalAlpha = 0.48 + 0.45 * sin(i + t)
    const w = i % 13 ? 1.1 : 2.1
    c.fillRect(radius * x, radius * y, w, w)
  }
  c.globalAlpha = 1
  for (let i = 0; i < 16; i++) {
    c.rotate(0.719)
    const size = 132 + 12 * sin(i + t)
    c.beginPath()
    c.ellipse(0, 0, size, 58 + 50 * sin(t * 0.36 + i), t * 0.16, 0, tau)
    c.strokeStyle = i % 2 ? '#28b7ff66' : '#027bff77'
    c.lineWidth = 0.85
    c.stroke()
  }
  glow(90, ['#fbffff', '#52faff', '#008bff8a', '#0036ff33', '#0027ff00'])
  c.restore()
  const flare = c.createLinearGradient(-245, 0, 245, 0)
  ;['#037aff00', '#128fff33', '#adffff', '#128fff33', '#037aff00'].forEach((col, i) =>
    flare.addColorStop(i / 4, col),
  )
  c.fillStyle = flare
  c.fillRect(-245, -0.5, 490, 1.2)
  c.globalCompositeOperation = 'source-over'
  if (p.mute) {
    c.fillStyle = '#0209139c'
    c.fillRect(-300, -300, 600, 600)
  }
}
export function Core(props: Props) {
  const main = useRef<HTMLCanvasElement>(null),
    wave = useRef<HTMLCanvasElement>(null)
  const latest = useRef(props)
  latest.current = props
  useEffect(() => {
    const c = main.current!.getContext('2d')!,
      w = wave.current!.getContext('2d')!
    c.setTransform(1.6, 0, 0, 1.6, 480, 480)
    let frame = 0,
      last = -1000
    const reduce = matchMedia('(prefers-reduced-motion: reduce)')
    function loop(ms: number) {
      frame = requestAnimationFrame(loop)
      if (ms - last < 32 || document.hidden) return
      const p = latest.current
      if (!reduce.matches || ms - last > 600 || p.level.current) {
        render(c, reduce.matches ? 0 : ms / 1000, p)
        last = ms
      }
      w.clearRect(0, 0, 480, 80)
      for (let i = 0; i < 79; i++) {
        const v = Math.abs(p.samples.current[Math.floor((i * 128) / 79)])
        const h =
          3 + Math.min(70, v * 210) + (p.busy ? Math.abs(Math.sin(i * 0.24 - ms * 0.005)) * 18 : 0)
        w.fillStyle = 'rgba(88,227,255,' + (0.12 + 0.87 * Math.sin((i / 79) * Math.PI)) + ')'
        w.fillRect(i * 6, 40 - h / 2, 3, h)
      }
    }
    loop(0)
    return () => cancelAnimationFrame(frame)
  }, [])
  return (
    <>
      <canvas
        className="core"
        ref={main}
        width="960"
        height="960"
        aria-label="Enerji çekirdeği ve işlemci kullanım halkası"
      />
      <canvas className="wave" ref={wave} width="480" height="80" aria-label="Ses sinyali" />
    </>
  )
}
