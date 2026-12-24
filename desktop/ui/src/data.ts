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
  conversation?: string
  windows?: {
    background?: boolean
    app: string
    minimized: boolean
    focused: boolean
    tabs: string[]
    partial: boolean
  }[]
  folders?: string[]
  error: string
  inflight: boolean
}
export function spoken(job: Job) {
  const summary = job.outputs.at(-1) ?? ''
  if (!job.windows?.length) return summary
  const visible = job.windows.filter((w) => !w.background)
  const names = [...new Set(visible.map((w) => w.app))].slice(0, 6)
  const tabs = visible.flatMap((w) => w.tabs).slice(0, 3)
  return [summary, names.join(', '), tabs.length ? 'Sekmelerden bazıları ' + tabs.join(', ') : '']
    .filter(Boolean)
    .join('. ')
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
  revision: string
  metrics: Metric
  jobs: Job[]
  stopped: boolean
  configured: boolean
  envKey: boolean
  model: string
  context: boolean
  paid: number
  daily: number
  dailyLocked: boolean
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
type Reply = {
  pcm?: string
  rate?: number
  id: string
  data?: unknown
  audio?: string
  mime?: string
  error?: string
}
type Desktop = {
  postMessage(message: unknown): void
  addEventListener(event: 'message', handler: (event: MessageEvent<Reply>) => void): void
}
const desktop = (globalThis as typeof globalThis & { chrome?: { webview?: Desktop } }).chrome?.webview
const pending = new Map<string, (reply: Reply) => void>()
desktop?.addEventListener('message', ({ data }) => pending.get(data.id)?.(data))

async function encodeAudio(blob: Blob) {
  const bytes = new Uint8Array(await blob.arrayBuffer())
  let binary = ''
  for (let i = 0; i < bytes.length; i += 16384)
    binary += String.fromCharCode(...bytes.subarray(i, i + 16384))
  return btoa(binary)
}
export async function api(
  path: string,
  data?: unknown,
  method?: string,
  chunk?: (base64: string, rate: number) => void,
): Promise<any> {
  if (!desktop) throw Error('JARVIS masaüstü bağlantısı yok.')
  const id = crypto.randomUUID()
  const body = data instanceof Blob ? await encodeAudio(data) : data
  const reply = await new Promise<Reply>((resolve, reject) => {
    const timer = window.setTimeout(
      () => {
        pending.delete(id)
        reject(Error('JARVIS zamanında yanıt vermedi.'))
      },
      path.startsWith('state') ? 12000 : 95000,
    )
    pending.set(id, (result) => {
      if (result.pcm && result.rate && chunk) {
        try {
          chunk(result.pcm, result.rate)
        } catch (e) {
          pending.delete(id)
          clearTimeout(timer)
          reject(e)
        }
        return
      }
      clearTimeout(timer)
      pending.delete(id)
      resolve(result)
    })
    try {
      desktop.postMessage({
        id,
        path,
        method: method ?? (data === undefined ? 'GET' : 'POST'),
        data: body,
        stream: !!chunk,
      })
    } catch (e) {
      clearTimeout(timer)
      pending.delete(id)
      reject(e)
    }
  })
  if (reply.error) throw Error(reply.error)
  if (reply.audio) {
    const raw = atob(reply.audio)
    const bytes = new Uint8Array(raw.length)
    for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i)
    return new Blob([bytes], { type: reply.mime })
  }
  return reply.data
}

export function useLive() {
  const [state, set] = useState<State>()
  const [live, online] = useState(false)
  const [history, append] = useState<Metric[]>([])
  useEffect(() => {
    let closed = false,
      stamp = 0,
      revision = ''
    async function sync() {
      while (!closed) {
        try {
          const next: State = await api('state?since=' + encodeURIComponent(revision))
          if (closed) return
          revision = next.revision
          online(true)
          set(next)
          if (stamp !== next.metrics.time) {
            stamp = next.metrics.time
            append((h) => [...h.slice(-39), next.metrics])
          }
        } catch {
          if (closed) return
          online(false)
          await new Promise((resolve) => setTimeout(resolve, 1500))
        }
      }
    }
    void sync()
    return () => {
      closed = true
    }
  }, [])
  return { state, history, live }
}
