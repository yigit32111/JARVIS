import { useEffect, useRef, useState } from 'react'
import { api } from './data'
import { encode, wakePhrase } from './sound'
import pcm from './pcm.js?raw'
export type Prefs = { lang: 'tr' | 'en'; voice: string; auto: boolean; cloud?: boolean }
export function useVoice(
  p: Prefs,
  send: (text: string) => void,
  fail: (e: unknown) => void,
  enabled: boolean,
) {
  const [mode, change] = useState('idle'),
    [wake, setWake] = useState(false)
  const level = useRef(0),
    samples = useRef(new Float32Array(128))
  const generation = useRef(0),
    release = useRef<() => void>(() => {}),
    finish = useRef<() => void>(() => {})
  const recognizer = useRef<any>(null)
  const Rec = (window as any).SpeechRecognition ?? (window as any).webkitSpeechRecognition
  function stop() {
    generation.current++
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
    if (
      !Rec ||
      !confirm(
        'Tarayıcı mikrofonu sürekli dinleyebilir ve sesi kendi tanıma servisine gönderebilir. “Hey Jarvis” sonrası komut OpenRouter’a iletilebilir. Açmak istiyor musun?',
      )
    )
      return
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
  async function speak(text: string, remote: boolean, opts: Prefs = p) {
    if (!enabled) return
    stop()
    const id = generation.current
    const content = text
      .replace(/[*_#`]+/g, ' ')
      .replace(/\s+/g, ' ')
      .trim()
      .slice(0, 1200)
    if (!content) {
      fail(Error('Okunacak metin yok.'))
      return
    }
    if (
      remote &&
      !confirm(
        'Yanıtın ilk 1200 karakteri seslendirme için OpenRouter’a gönderilecek. Bir ücretli çağrıyı onaylıyor musun?',
      )
    )
      return
    change('loading')
    try {
      const ctx = new AudioContext()
      release.current = () => void ctx.close()
      const unlock = ctx.resume()
      const blob: Blob = remote
        ? await api('speech', { text: content, voice: opts.voice, approved: true })
        : await api('speech/windows', { text: content, lang: opts.lang })
      if (id !== generation.current) return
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
        if (id === generation.current) stop()
      }
      src.start()
      change('speaking')
    } catch (e) {
      if (id !== generation.current) return
      stop()
      if (remote) {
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
        fail(e)
        return
      }
      const utter = new SpeechSynthesisUtterance(content)
      utter.voice = local
      utter.lang = local.lang
      const token = generation.current
      utter.onend = () => {
        if (token === generation.current) stop()
      }
      utter.onerror = () => {
        if (token === generation.current) {
          stop()
          fail(e)
        }
      }
      change('speaking')
      window.speechSynthesis.speak(utter)
    }
  }
  async function mic() {
    if (mode === 'recording') {
      finish.current()
      return
    }
    if (!enabled || mode === 'loading') return
    disableWake()
    stop()
    if (
      !confirm(
        'Mikrofon kaydı en fazla 30 saniye sürer. Durdurunca OpenRouter Whisper’a gönderilir ve bir ücretli çağrı kullanır. Başlatılsın mı?',
      )
    )
      return
    const id = generation.current
    change('loading')
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const end = () => stream.getTracks().forEach((t) => t.stop())
      if (id !== generation.current) {
        end()
        return
      }
      release.current = end
      const ctx = new AudioContext({ sampleRate: 16000 })
      await ctx.resume()
      release.current = () => {
        end()
        void ctx.close()
      }
      const moduleUrl = URL.createObjectURL(new Blob([pcm], { type: 'text/javascript' }))
      try {
        await ctx.audioWorklet.addModule(moduleUrl)
      } finally {
        URL.revokeObjectURL(moduleUrl)
      }
      if (id !== generation.current) return
      const src = ctx.createMediaStreamSource(stream),
        rec = new AudioWorkletNode(ctx, 'pcm')
      const close = meter(ctx, src),
        chunks: Float32Array[] = []
      src.connect(rec)
      rec.connect(ctx.destination)
      rec.port.onmessage = (e) => chunks.push(e.data)
      const timer = setTimeout(() => finish.current(), 29000)
      release.current = () => {
        clearTimeout(timer)
        rec.disconnect()
        end()
        close()
      }
      finish.current = async () => {
        release.current()
        release.current = () => {}
        finish.current = () => {}
        level.current = 0
        samples.current.fill(0)
        change('loading')
        try {
          const out = await api('transcribe?lang=' + p.lang + '&approved=yes', encode(chunks))
          if (id === generation.current) {
            stop()
            send(out.text)
          }
        } catch (e) {
          if (id === generation.current) {
            stop()
            fail(e)
          }
        }
      }
      change('recording')
    } catch (e) {
      if (id === generation.current) {
        stop()
        fail(e)
      }
    }
  }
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
  return { mode, level, samples, mic, stop, speak, toggleWake, wake, canWake: !!Rec, disableWake }
}
