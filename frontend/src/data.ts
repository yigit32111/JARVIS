import { useState, useEffect } from 'react'
export type Step = { tool: string; arg: string; model?: string }
export type Job = {
  id: number
  text: string
  status: string
  due: number
  created: number
  repeat: number
  plan: Step[]
  outputs: string[]
  pending?: Step
  error: string
  inflight: boolean
}
export type Metric = {
  cpu: number
  ram: number
  gpu: number | null
  gpuName?: string
  ramGB: number
  disk: number
  uptime: number
  time: number
  battery: number | null
}
export type State = {
  metrics: Metric
  jobs: Job[]
  stopped: boolean
  configured: boolean
  envKey: boolean
  model: string
  context: boolean
  paid: number
  daily: number
  healthy: boolean
  tools: string[]
}
export const labels: Record<string, string> = {
  running: 'Çalışıyor',
  queued: 'Sırada',
  paused: 'Duraklatıldı',
  approval: 'Onay bekliyor',
  failed: 'Başarısız',
  done: 'Tamamlandı',
  cancelled: 'İptal edildi',
}
export const active = (j: Job) => ['queued', 'running', 'approval', 'paused'].includes(j.status)
export const time = (s: number) =>
  new Date(s * 1000).toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' })
export async function api(path: string, data?: unknown, method?: string) {
  const wav = data instanceof Blob
  const r = await fetch('/api/' + path, {
    method: method ?? (data === undefined ? 'GET' : 'POST'),
    headers: { 'X-Jarvis': '1', 'Content-Type': wav ? 'audio/wav' : 'application/json' },
    body: wav ? data : JSON.stringify(data),
  })
  if (!r.ok) throw Error((await r.json().catch(() => null))?.error ?? 'İşlem başarısız.')
  return path.startsWith('speech') ? r.blob() : r.json()
}
export function useLive() {
  const [state, set] = useState<State>()
  const [live, online] = useState(false)
  const [history, append] = useState<Metric[]>([])
  useEffect(() => {
    let ws: WebSocket,
      timer: number,
      closed = false,
      stamp = 0
    function connect() {
      ws = new WebSocket((location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws')
      ws.onmessage = (e) => {
        const next: State = JSON.parse(e.data)
        online(true)
        set(next)
        if (stamp !== next.metrics.time) {
          stamp = next.metrics.time
          append((h) => [...h.slice(-39), next.metrics])
        }
      }
      ws.onclose = () => {
        online(false)
        if (!closed) timer = window.setTimeout(connect, 2000)
      }
    }
    connect()
    return () => {
      closed = true
      clearTimeout(timer)
      ws.close()
    }
  }, [])
  return { state, history, live }
}
