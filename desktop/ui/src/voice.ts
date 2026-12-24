import { useEffect, useRef, useState } from 'react'
import { api, spoken, type Job } from './data'
import { wakePhrase } from './sound'
import { record } from './record'
import { endPhrase, unclear } from './turn'
import { PcmPlayer } from './stream'
import { watchSpeech } from './interrupt'
export type Prefs = {
  lang: 'tr' | 'en'
  voice: string
  auto: boolean
  cloud?: boolean
  interrupt?: boolean
  recognition?: 'default' | 'whisper' | 'accurate'
}
export function useVoice(
  p: Prefs,
  send: (text: string) => void,
  fail: (e: unknown) => void,
  enabled: boolean,
  configured: boolean,
  jobs: Job[],
) {
  const [mode, change] = useState('idle'),
    [wake, setWake] = useState(false)
  const level = useRef(0),
    samples = useRef(new Float32Array(128))
  const generation = useRef(0),
    release = useRef<() => void>(() => {}),
    finish = useRef<() => void>(() => {})
  const session = useRef('')
  const interrupt = useRef<() => void>(() => {})
  const retries = useRef(0)
  const input = useRef<MediaStream | null>(null)
  const [conversation, setConversation] = useState(false)
  const [waiting, waitFor] = useState<number>()
  const recognizer = useRef<any>(null)
  const Rec = (window as any).SpeechRecognition ?? (window as any).webkitSpeechRecognition
  function stop() {
    input.current?.getTracks().forEach((track) => track.stop())
    input.current = null
    session.current = ''
    retries.current = 0
    setConversation(false)
    waitFor(undefined)
    reset()
  }
  function reset() {
    generation.current++
    interrupt.current()
    interrupt.current = () => {}
    finish.current = () => {}
    release.current()
    release.current = () => {}
    window.speechSynthesis?.cancel()
    change('idle')
    level.current = 0
    samples.current.fill(0)
  }
  function disableWake() {
    if (recognizer.current) {
      recognizer.current.onend = null
      recognizer.current.abort()
      recognizer.current = null
    }
    setWake(false)
  }
  function toggleWake() {
    if (wake) {
      disableWake()
      return
    }
    if (!Rec || !enabled) return
    stop()
    const r = new Rec()
    r.lang = p.lang === 'tr' ? 'tr-TR' : 'en-US'
    r.continuous = true
    r.interimResults = false
    let until = 0
    r.onresult = (e: any) => {
      const text = e.results[e.resultIndex][0].transcript.trim()
      const command = wakePhrase(text)
      if (command !== undefined) {
        stop()
        until = Date.now() + 7000
      }
      if (Date.now() < until && (command ?? text)) {
        until = 0
        send(command ?? text)
      }
    }
    r.onerror = () => {
      disableWake()
      fail(Error('Uyandırma servisi kullanılamıyor.'))
    }
    r.onend = () => {
      if (recognizer.current === r) {
        setWake(false)
        recognizer.current = null
      }
    }
    recognizer.current = r
    r.start()
    setWake(true)
  }
  function meter(ctx: AudioContext, src: AudioNode) {
    const a = ctx.createAnalyser()
    a.fftSize = 128
    src.connect(a)
    let id = 0
    const tick = () => {
      a.getFloatTimeDomainData(samples.current)
      level.current = Math.min(1, Math.max(...samples.current.map(Math.abs)) * 4)
      id = requestAnimationFrame(tick)
    }
    tick()
    return () => {
      cancelAnimationFrame(id)
      void ctx.close()
    }
  }
  function afterReply() {
    if (!session.current || document.hidden) return stop()
    reset()
    change('loading')
    const timer = window.setTimeout(() => void listen(), 75)
    release.current = () => clearTimeout(timer)
  }
  async function speak(text: string, remote: boolean, opts: Prefs = p, inCall = false) {
    if (!enabled) return
    if (inCall) reset()
    else stop()
    const id = generation.current
    const speaking = () => {
      change('speaking')
      if (inCall && p.interrupt !== false && input.current) {
        interrupt.current = watchSpeech(input.current, (frames) => {
          if (id === generation.current) void listen(frames)
        })
      }
    }
    const content = text
      .replace(/[*_#`]+/g, ' ')
      .replace(/\s+/g, ' ')
      .trim()
      .slice(0, 1200)
    if (!content) {
      stop()
      fail(Error('Okunacak metin yok.'))
      return
    }
    change('loading')
    try {
      const ctx = new AudioContext()
      release.current = () => void ctx.close()
      const unlock = ctx.resume()
      let detach: (() => void) | undefined
      const player = new PcmPlayer(
        ctx,
        (node) => {
          detach = meter(ctx, node)
          speaking()
        },
        () => {
          if (id === generation.current) afterReply()
        },
      )
      release.current = () => {
        player.stop()
        if (detach) detach()
        else void ctx.close()
      }
      const blob = remote
        ? await api('speech', { text: content, voice: opts.voice }, 'POST', (chunk, rate) => {
            if (id === generation.current) player.push(chunk, rate)
          })
        : await api('speech/windows', { text: content, lang: opts.lang })
      if (id !== generation.current) return
      if (blob.streamed) {
        await unlock
        if (id === generation.current) player.end()
        return
      }
      player.stop()
      const decoded = await ctx.decodeAudioData(await blob.arrayBuffer())
      if (id !== generation.current) return
      await Promise.race([
        unlock,
        new Promise((_, reject) => setTimeout(() => reject(Error('Ses için sayfaya tıkla.')), 2500)),
      ])
      if (id !== generation.current) return
      const src = ctx.createBufferSource()
      src.buffer = decoded
      src.connect(ctx.destination)
      const close = meter(ctx, src)
      release.current = () => {
        src.onended = null
        src.stop()
        src.disconnect()
        close()
      }
      src.onended = () => {
        if (id === generation.current) afterReply()
      }
      src.start()
      speaking()
    } catch (e) {
      if (id !== generation.current) return
      reset()
      if (remote) {
        stop()
        fail(
          Error(
            (e instanceof Error ? e.message : 'Ses oynatılamadı.') +
              ' Cihaz sesi için Ayarlar → Ses kaynağı bölümünü kullanabilirsin.',
          ),
        )
        return
      }
      // A browser fallback must not send the user's text to another provider.
      const local = window.speechSynthesis
        ?.getVoices()
        .find((v) => v.localService && v.lang.toLowerCase().startsWith(opts.lang))
      if (!local) {
        stop()
        fail(e)
        return
      }
      const utter = new SpeechSynthesisUtterance(content)
      utter.voice = local
      utter.lang = local.lang
      const token = generation.current
      utter.onend = () => {
        if (token === generation.current) afterReply()
      }
      utter.onerror = () => {
        if (token === generation.current) {
          stop()
          fail(e)
        }
      }
      speaking()
      window.speechSynthesis.speak(utter)
    }
  }
  async function listen(prefix: Float32Array[] = []) {
    if (!enabled || !configured) {
      stop()
      fail(Error('Sesli giriş için OpenRouter anahtarını kaydet.'))
      return
    }
    disableWake()
    reset()
    const id = generation.current
    const controller = new AbortController()
    release.current = () => controller.abort()
    change('loading')
    try {
      if (!input.current) {
        const stream = await navigator.mediaDevices.getUserMedia({
          audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
        })
        if (controller.signal.aborted) {
          stream.getTracks().forEach((track) => track.stop())
          return
        }
        input.current = stream
      }
      const audio = await record(
        input.current,
        controller.signal,
        !!session.current,
        meter,
        (finishTurn) => {
          finish.current = finishTurn
          change('recording')
        },
        prefix,
      )
      if (id !== generation.current) return
      if (!audio) {
        stop()
        fail(Error('Ses algılanmadı. Mikrofon kapatıldı.'))
        return
      }
      finish.current = () => {}
      level.current = 0
      samples.current.fill(0)
      change('loading')
      const out = await api(
        'transcribe?lang=' + p.lang + '&engine=' + (p.recognition || 'default'),
        audio,
      )
      if (id !== generation.current) return
      if (unclear(out.text)) {
        fail(Error('Sesi net anlayamadım. Tekrar söyler misin?'))
        if (session.current && retries.current++ < 1) return afterReply()
        return stop()
      }
      retries.current = 0
      if (!session.current) {
        stop()
        send(out.text)
        return
      }
      if (endPhrase(out.text)) return stop()
      change('waiting')
      const job = await api('jobs', { text: out.text, conversation: session.current })
      if (id === generation.current) waitFor(job.id)
    } catch (e) {
      if (id === generation.current) {
        stop()
        fail(e)
      }
    }
  }
  function toggleConversation() {
    if (session.current) return stop()
    if (!enabled || !configured) return
    session.current = crypto.randomUUID()
    setConversation(true)
    void listen()
  }
  function mic() {
    if (mode === 'recording') return finish.current()
    if (mode !== 'loading' && mode !== 'waiting') void listen()
  }
  const job = waiting === undefined ? undefined : jobs.find((item) => item.id === waiting)
  useEffect(() => {
    if (!session.current || !job || job.status === 'queued' || job.status === 'running') return
    waitFor(undefined)
    if (job.status !== 'done') {
      stop()
      if (job.status === 'approval') fail(Error('Görüşme durdu. İşlemi sohbetten kontrol et.'))
      return
    }
    void speak(spoken(job), !job.windows && !!p.cloud, p, true)
  }, [waiting, job?.status])
  useEffect(() => {
    const hidden = () => {
      if (document.hidden) {
        stop()
        disableWake()
      }
    }
    document.addEventListener('visibilitychange', hidden)
    return () => document.removeEventListener('visibilitychange', hidden)
  }, [])
  useEffect(() => {
    if (!enabled) {
      stop()
      disableWake()
    }
  }, [enabled])
  useEffect(() => {
    const hotkey = (e: KeyboardEvent) => {
      if (e.key === 'F4') {
        e.preventDefault()
        if (wake || mode !== 'idle') {
          stop()
          disableWake()
        } else void mic()
      }
    }
    window.addEventListener('keydown', hotkey)
    return () => window.removeEventListener('keydown', hotkey)
  })
  useEffect(
    () => () => {
      stop()
      disableWake()
    },
    [],
  )
  return {
    mode,
    level,
    samples,
    mic,
    stop,
    speak,
    toggleWake,
    wake,
    canWake: !!Rec,
    disableWake,
    conversation,
    toggleConversation,
  }
}
