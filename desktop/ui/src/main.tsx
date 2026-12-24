import { createRoot } from 'react-dom/client'
import { useEffect, useRef, useState } from 'react'
import {
  AudioLines,
  BrainCircuit,
  CalendarClock,
  ChevronRight,
  CircleHelp,
  Cloud,
  History,
  Maximize,
  MessageSquare,
  Mic,
  MicOff,
  OctagonX,
  Phone,
  PhoneOff,
  SendHorizontal,
  Settings2,
  ShieldCheck,
  Square,
  Trash2,
  Volume2,
  VolumeX,
  Wifi,
  X,
  Command,
} from 'lucide-react'
import { gsap } from 'gsap'
import { useGSAP } from '@gsap/react'
import '@fontsource-variable/geist'
import './style.css'
import { Core } from './Core'
import { Telemetry } from './Telemetry'
import { InspectButtons, LocalWindows } from './Inspect'
import { Panels, JobActions } from './Panels'
import { spoken, active, api, labels, time, useLive } from './data'
import { useVoice, type Prefs } from './voice'

gsap.registerPlugin(useGSAP)
const suggestions = [
  ['system', 'Sistem durumunu göster'],
  ['settings', 'Windows ayarlarını aç'],
  ['music', 'Müzik aç'],
]
function App() {
  const { state, history, live } = useLive()
  const [panel, open] = useState(''),
    [input, fill] = useState(''),
    [error, notify] = useState('')
  const [date, tick] = useState(new Date())
  const [prefs, setPrefs] = useState<Prefs>(
    () =>
      JSON.parse(localStorage.getItem('voice') || 'null') || {
        lang: 'tr',
        voice: 'Charon',
        auto: false,
      },
  )
  const fail = (e: unknown) => notify(e instanceof Error ? e.message : 'İşlem tamamlanamadı.')
  const chat = useRef<HTMLDivElement>(null),
    field = useRef<HTMLTextAreaElement>(null)
  const jobs = state?.jobs ?? [],
    busy = jobs.some((j) => j.status === 'running'),
    enabled = live && !state?.stopped
  function save(p: Prefs) {
    setPrefs(p)
    localStorage.setItem('voice', JSON.stringify(p))
  }
  async function send(text: string, due = 0, repeat = 0) {
    if (!text.trim()) return
    try {
      await api('jobs', { text, due, repeat })
      fill('')
    } catch (e) {
      fail(e)
      throw e
    }
  }
  const submit = (s: string) => void send(s).catch(() => {})
  const available = state?.tools.includes('voice')
  const voice = useVoice(prefs, submit, fail, enabled && !!available, !!state?.configured, jobs)
  useEffect(() => {
    if (panel) {
      voice.stop()
      voice.disableWake()
    }
  }, [panel])
  const mode = voice.mode,
    recording = mode === 'recording'
  const status = !live
    ? 'Bağlanıyor'
    : state?.stopped
      ? 'Durduruldu'
      : recording
        ? 'Dinliyorum'
        : mode === 'speaking'
          ? 'Konuşuyorum'
          : mode === 'loading'
            ? 'Ses işleniyor'
            : mode === 'waiting'
              ? 'Yanıt bekliyorum'
              : busy
                ? 'İşleniyor'
                : jobs.some((j) => j.pending)
                  ? 'Onay bekliyor'
                  : voice.wake
                    ? 'Uyandırma açık'
                    : 'Komut bekliyor'
  const seen = useRef<Set<number> | null>(null)
  const signature = jobs.map((j) => j.id + j.status + j.outputs.length).join()
  useEffect(() => {
    const id = setInterval(() => tick(new Date()), 1000)
    return () => clearInterval(id)
  }, [])
  useEffect(() => {
    if (!state) return
    if (chat.current) chat.current.scrollTop = chat.current.scrollHeight
    const done = jobs.filter((j) => j.status === 'done')
    const fresh = done.find((j) => !j.conversation && !seen.current?.has(j.id))
    if (seen.current && fresh && prefs.auto && voice.mode === 'idle' && state.tools.includes('voice'))
      void voice.speak(spoken(fresh), !fresh.windows && !!prefs.cloud && state.configured)
    seen.current = new Set(done.map((j) => j.id))
  }, [signature])
  useEffect(() => {
    if (error) {
      const id = setTimeout(() => notify(''), 6000)
      return () => clearTimeout(id)
    }
  }, [error])
  useGSAP(() => {
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
      gsap.from('.panel', { opacity: 0, y: 12, duration: 0.5, stagger: 0.08, clearProps: 'all' })
      gsap.from('.core', {
        scale: 0.85,
        opacity: 0,
        duration: 0.95,
        ease: 'power3.out',
        clearProps: 'all',
      })
    }
  }, [])
  useGSAP(() => {
    if (!matchMedia('(prefers-reduced-motion: reduce)').matches)
      gsap.from('.status', { opacity: 0.4, y: 3, duration: 0.3 })
  }, [status])
  const stop = () => {
    voice.stop()
    voice.disableWake()
    api('power/' + (state?.stopped ? 'unlock' : 'stop'), {}).catch(fail)
  }
  const mic = () => {
    if (!state?.configured && mode === 'idle') open('settings')
    else void voice.mic()
  }
  const fullscreen = () => {
    ;(document.fullscreenElement
      ? document.exitFullscreen()
      : document.documentElement.requestFullscreen()
    ).catch(fail)
  }
  const saveVoice = (p: Prefs) => {
    voice.disableWake()
    save(p)
  }
  return (
    <div className="shell">
      <header>
        <h1>
          <img src="/mark.svg" alt="" />
          J.A.R.V.I.S
        </h1>
        <div className={'connection ' + (!enabled || !state?.healthy ? 'offline' : '')}>
          <i />
          {!live
            ? 'Bağlantı yok'
            : state?.stopped
              ? 'Durduruldu'
              : state?.healthy
                ? 'Sistem çevrimiçi'
                : 'Servis hatası'}
        </div>
        <div className="date">
          <strong>{date.toLocaleTimeString('tr-TR')}</strong>
          <span>
            {date.toLocaleDateString('tr-TR', { day: '2-digit', month: 'long', year: 'numeric' })}
          </span>
        </div>
        <nav>
          {document.fullscreenEnabled && (
            <button title="Tam ekran" onClick={fullscreen}>
              <Maximize />
            </button>
          )}
          <button title="Ayarlar" disabled={!state} onClick={() => open('settings')}>
            <Settings2 />
          </button>
        </nav>
      </header>
      <main>
        <Telemetry history={history} jobs={jobs} open={open} />
        <section className="center">
          <div className="scope">
            <span />
            <span />
            <span />
            <span />
            <Core
              power={state?.metrics.cpu ?? 0}
              busy={busy || mode === 'loading'}
              level={voice.level}
              samples={voice.samples}
              mute={!enabled}
            />
          </div>
          <div className="status" role="status">
            {status}
          </div>
          <div className="controls">
            <button
              disabled={!enabled || !available || voice.conversation}
              title={prefs.auto ? 'Otomatik sesi kapat' : 'Otomatik seslendir'}
              aria-pressed={prefs.auto}
              onClick={() => {
                voice.stop()
                save({ ...prefs, auto: !prefs.auto })
              }}
            >
              {prefs.auto ? <Volume2 /> : <VolumeX />}
            </button>
            <button
              className={'mic ' + (recording ? 'recording' : '')}
              disabled={!enabled || !available || mode === 'waiting'}
              title={
                recording
                  ? 'Kaydı bitir'
                  : mode === 'loading'
                    ? 'İptal et'
                    : mode === 'speaking'
                      ? 'Sözünü kes ve konuş'
                      : 'Mikrofon (F4)'
              }
              onClick={mode === 'loading' ? voice.stop : mic}
            >
              {recording || mode === 'loading' ? <Square /> : <Mic />}
            </button>
            {mode !== 'idle' ? (
              <button title="Sesi durdur" onClick={voice.stop}>
                <Square />
              </button>
            ) : voice.canWake ? (
              <button
                disabled={!enabled || !available}
                aria-pressed={voice.wake}
                title="Hey Jarvis · Mikrofonu açık tutar ve sesi tanıma servisine gönderebilir"
                onClick={voice.toggleWake}
              >
                {voice.wake ? <MicOff /> : <AudioLines />}
              </button>
            ) : (
              <button title="Komutlar" onClick={() => open('help')}>
                <Command />
              </button>
            )}
          </div>
          <div className="voice-options">
            {available && (
              <button
                className="conversation"
                disabled={!enabled}
                aria-pressed={voice.conversation}
                title={
                  voice.conversation
                    ? 'Görüşmeyi bitir (F4)'
                    : 'OpenRouter · Sesli giriş ücretlidir. Sessizlikte otomatik gönderir.'
                }
                onClick={() => (state?.configured ? voice.toggleConversation() : open('settings'))}
              >
                {voice.conversation ? <PhoneOff /> : <Phone />}
                {voice.conversation ? 'Görüşmeyi bitir' : 'Sesli sohbet'}
              </button>
            )}
            <button
              className={'provider ' + (state?.configured ? 'ready' : '')}
              title={state?.configured ? state.model : 'OpenRouter anahtarı ekle'}
              onClick={() => open('settings')}
              disabled={!state}
            >
              <Cloud />
              OpenRouter <span>·</span> {state?.configured ? state.model : 'Anahtar ekle'}{' '}
              <ChevronRight />
            </button>
          </div>
          {voice.conversation && (
            <small className="call-note">
              {mode === 'speaking' && prefs.interrupt !== false ? 'Araya girebilirsin · ' : ''}
              OpenRouter · {state?.paid}/{state?.daily} ücretli çağrı · F4 ile bitir
            </small>
          )}
        </section>
        <section className="panel chat">
          <h2>
            <MessageSquare />
            Sohbet
            <button
              title="Geçmişi temizle"
              disabled={!jobs.some((j) => !active(j))}
              onClick={() => {
                if (confirm('Tamamlanan ve iptal edilen görevlerin geçmişi silinsin mi?'))
                  api('history', {}, 'DELETE').catch(fail)
              }}
            >
              <Trash2 />
            </button>
          </h2>
          <InspectButtons tools={state?.tools ?? []} enabled={enabled} submit={submit} />
          <div className="messages" ref={chat} role="log">
            <div className="author">
              <img src="/mark.svg" alt="" />
              JARVIS
            </div>
            <div className="bubble">Merhaba, bugün sana nasıl yardımcı olabilirim?</div>
            {!jobs.length && (
              <div className="suggestions">
                {suggestions
                  .filter(([tool]) => state?.tools.includes(tool))
                  .map(([, s]) => (
                    <button disabled={!enabled} key={s} onClick={() => submit(s)}>
                      {s}
                      <ChevronRight />
                    </button>
                  ))}
              </div>
            )}
            {[...jobs]
              .sort((a, b) => a.id - b.id)
              .map((j) => (
                <div className="turn" key={j.id}>
                  <div className="user">{j.text}</div>
                  <div className="author">
                    <img src="/mark.svg" alt="" />
                    JARVIS <small>{time(j.created)}</small>
                  </div>
                  {j.outputs.map((out, i) => (
                    <div className="bubble" key={i}>
                      {out}
                    </div>
                  ))}
                  {j.windows && <LocalWindows items={j.windows} />}
                  {j.error && <p className="danger">{j.error}</p>}
                  {j.folders?.map((path) => (
                    <button
                      key={path}
                      className="folder-option"
                      disabled={!enabled}
                      onClick={() => submit('/klasör ' + path)}
                    >
                      {path}
                      <ChevronRight />
                    </button>
                  ))}
                  {active(j) && (
                    <small>
                      {labels[j.status]} {j.due > Date.now() / 1000 ? time(j.due) : ''}
                    </small>
                  )}
                  {j.status === 'cancelled' && <small>İptal edildi</small>}
                  {j.status === 'done' && available && (
                    <button
                      disabled={!enabled}
                      title={
                        !j.windows && prefs.cloud ? 'OpenRouter ile seslendir' : 'Cihaz sesiyle oku'
                      }
                      className="read"
                      onClick={() =>
                        !j.windows && prefs.cloud && !state?.configured
                          ? open('settings')
                          : void voice.speak(spoken(j), !j.windows && !!prefs.cloud)
                      }
                    >
                      <Volume2 />
                      Seslendir
                    </button>
                  )}
                  <JobActions j={j} fail={fail} />
                </div>
              ))}
          </div>
          <form
            className="compose"
            onSubmit={(e) => {
              e.preventDefault()
              submit(input)
            }}
          >
            <textarea
              rows={1}
              ref={field}
              aria-label="Komut"
              disabled={!enabled}
              value={input}
              onChange={(e) => fill(e.target.value)}
              placeholder={
                !live ? 'Bağlanıyor…' : state?.stopped ? 'Acil durdurma etkin' : 'Bir komut yaz…'
              }
              maxLength={4000}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
                  e.preventDefault()
                  if (enabled) submit(input)
                }
              }}
            />
            <button title="Gönder" disabled={!enabled || !input.trim()}>
              <SendHorizontal />
            </button>
          </form>
          <div className="chatlinks">
            <button onClick={() => open('help')}>
              <CircleHelp />
              Komutlar
            </button>
            <button onClick={() => open('schedule')}>
              <CalendarClock />
              Planla
            </button>
          </div>
        </section>
      </main>
      <footer>
        <span>
          <ShieldCheck />
          İzin denetimi
        </span>
        <span>
          <Wifi />
          {live ? 'Bağlı' : 'Çevrimdışı'}
        </span>
        <button onClick={() => open('memory')}>
          <BrainCircuit />
          Hafıza
        </button>
        <button onClick={() => open('logs')}>
          <History />
          İşlem kayıtları
        </button>
        <button className="danger" disabled={!live} onClick={stop}>
          <OctagonX />
          {state?.stopped ? 'Kilidi aç' : 'Acil durdur'}
        </button>
      </footer>
      {panel && state && (
        <Panels
          {...{ panel, state, prefs, send, fail, error }}
          preview={(p) =>
            void voice.speak(
              p.lang === 'tr' ? 'Merhaba, ben Jarvis.' : 'Hello, I am Jarvis.',
              !!p.cloud,
              p,
            )
          }
          stopAudio={voice.stop}
          audioBusy={mode !== 'idle'}
          save={saveVoice}
          fill={(s) => {
            fill(s)
            setTimeout(() => field.current?.focus(), 30)
          }}
          close={() => open('')}
        />
      )}
      {error && !panel && (
        <div className="toast" role="alert">
          {error}
          <button title="Kapat" onClick={() => notify('')}>
            <X />
          </button>
        </div>
      )}
    </div>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
