import { useState, useEffect, useRef } from 'react'
import { X, Trash2, PenLine, Check, ShieldCheck } from 'lucide-react'
import { api, active, labels, time, type Job, type State } from './data'
import { ScreenPreview } from './Inspect'
import type { Prefs } from './voice'
type Actions = { fail: (e: unknown) => void; close: () => void }
const titles: Record<string, string> = {
  tasks: 'Görevler',
  schedule: 'Görev planla',
  settings: 'Ayarlar',
  memory: 'Hafıza',
  logs: 'İşlem kayıtları',
  help: 'Komutlar',
}
export function JobActions({ j, fail }: { j: Job; fail: Actions['fail'] }) {
  const [pending, set] = useState(false)
  const run = (action: string) => {
    set(true)
    api('jobs/' + j.id + '/' + action, {})
      .catch(fail)
      .finally(() => set(false))
  }
  const step = j.pending
  if (!active(j)) return null
  return (
    <div className="job">
      {step && (
        <div className="approve">
          <b>
            <ShieldCheck /> Onay gerekiyor ·{' '}
            {step.tool === 'recycle' ? 'Geri Dönüşüm Kutusu' : step.tool}
          </b>
          {step.model && <p>OpenRouter · {step.model} · Ücret uygulanabilir.</p>}
          {step.tool === 'vision' && <ScreenPreview id={j.id} fail={fail} />}
          {step.tool === 'write' && <p>Mevcut dosya aynı isimdeyse üzerine yazılacak.</p>}
          {step.tool === 'recycle' && (
            <p>
              Tüm sürücülerdeki Geri Dönüşüm Kutusu içeriği kalıcı olarak silinecek. Bu işlemi geri
              alamazsın.
            </p>
          )}
          {step.arg && <pre>{step.arg}</pre>}
        </div>
      )}
      <div className="actions">
        {step?.tool === 'vision' ? null : step ? (
          <button
            disabled={pending}
            className={step.tool === 'recycle' ? 'danger' : 'primary'}
            onClick={() => run('approve')}
          >
            {step.tool === 'recycle' ? 'Kalıcı olarak boşalt' : 'Bir kez onayla'}
          </button>
        ) : j.status === 'paused' ? (
          <button disabled={pending} onClick={() => run('resume')}>
            Sürdür
          </button>
        ) : (
          !j.inflight && (
            <button disabled={pending} onClick={() => run('pause')}>
              Duraklat
            </button>
          )
        )}
        <button disabled={pending} onClick={() => run('cancel')}>
          {step ? 'Reddet' : 'İptal et'}
        </button>
      </div>
    </div>
  )
}
type Props = Actions & {
  panel: string
  error: string
  state: State
  prefs: Prefs
  save: (p: Prefs) => void
  send: (text: string, due: number, repeat: number) => Promise<void>
  fill: (s: string) => void
  preview: (p: Prefs) => void
  stopAudio: () => void
  audioBusy: boolean
}
function Settings({ state, prefs, save, fail, close, preview, audioBusy, stopAudio }: Props) {
  const [key, setKey] = useState(''),
    [model, setModel] = useState(state.model),
    [daily, setDaily] = useState(String(state.daily)),
    [p, set] = useState(prefs),
    [context, share] = useState(state.context)
  const [verified, report] = useState('')
  // The dialog may be reopened before the next desktop state message arrives.
  useEffect(() => setDaily(String(state.daily)), [state.daily])
  useEffect(() => setModel(state.model), [state.model])
  useEffect(() => share(state.context), [state.context])
  const submit = async (remove = false) => {
    try {
      await api('settings', {
        key: remove ? '' : key.trim() || undefined,
        model,
        context,
        daily: state.dailyLocked ? undefined : Number(daily),
      })
      save(p)
      close()
    } catch (e) {
      fail(e)
    }
  }
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault()
        void submit()
      }}
    >
      <h3>OpenRouter</h3>
      {state.envKey ? (
        <p>Anahtar ortam değişkeninden alınıyor.</p>
      ) : (
        <label>
          API anahtarı
          <input
            type="password"
            autoComplete="new-password"
            value={key}
            placeholder={state.configured ? 'Kayıtlı · Değiştirmek için yaz' : 'sk-or-…'}
            onChange={(e) => setKey(e.target.value)}
          />
        </label>
      )}
      {state.configured && (
        <>
          <button
            type="button"
            onClick={() =>
              api('verify', {})
                .then((data) =>
                  report(
                    data.limit == null
                      ? 'Anahtar doğrulandı. Sağlayıcıda anahtar limiti yok.'
                      : 'Anahtar doğrulandı. Kalan limit ' + data.remaining,
                  ),
                )
                .catch(fail)
            }
          >
            Kayıtlı anahtarı doğrula
          </button>
          {verified && <p role="status">{verified}</p>}
        </>
      )}
      <label>
        Sohbet modeli
        <input value={model} required onChange={(e) => setModel(e.target.value)} />
      </label>
      <p>
        Sohbet, sesli giriş ve OpenRouter seslendirmesi ek onay olmadan çalışır. Ücretli çağrılar günlük
        sınırdan düşer. Bugün {state.paid} / {state.daily} ücretli çağrı kullanıldı.
      </p>
      <label>
        Günlük ücretli çağrı sınırı
        <input
          type="number"
          min={0}
          max={10000}
          step={1}
          required
          value={daily}
          disabled={state.dailyLocked}
          onChange={(event) => setDaily(event.target.value)}
        />
      </label>
      <p>
        {state.dailyLocked
          ? 'Sınırı JARVIS_PAID_CALLS belirliyor.'
          : '0 girersen ücretli çağrılar kapanır.'}{' '}
        Bir sesli tur konuşma tanıma, model ve ses kaynağına göre 1–3 ücretli çağrı kullanabilir.
      </p>
      <label className="check">
        <input type="checkbox" checked={context} onChange={(e) => share(e.target.checked)} />
        Son üç sohbeti ve dört tercihi modelle paylaş
      </label>
      <h3>Sesli iletişim</h3>
      <label>
        Konuşma tanıma
        <select
          value={p.recognition || 'default'}
          onChange={(e) => set({ ...p, recognition: e.target.value as Prefs['recognition'] })}
        >
          <option value="default">Varsayılan · OpenRouter</option>
          <option value="accurate">GPT-4o Transcribe</option>
          <option value="whisper">Whisper 1</option>
        </select>
      </label>
      <label className="check">
        <input
          type="checkbox"
          checked={p.interrupt !== false}
          onChange={(e) => set({ ...p, interrupt: e.target.checked })}
        />
        Konuşunca JARVIS’in sözünü kes
      </label>
      <p>
        Yankı engelleme destekleniyorsa sesli yanıtta mikrofon konuşmanı algılar. Hoparlör yankı
        yapıyorsa bu ayarı kapat.
      </p>
      <div className="pair">
        <label>
          Konuşma dili
          <select value={p.lang} onChange={(e) => set({ ...p, lang: e.target.value as Prefs['lang'] })}>
            <option value="tr">Türkçe</option>
            <option value="en">English</option>
          </select>
        </label>
        <label>
          OpenRouter sesi
          <select
            disabled={!p.cloud}
            value={p.voice}
            onChange={(e) => set({ ...p, voice: e.target.value })}
          >
            {['Charon', 'Kore', 'Puck', 'Zephyr', 'Leda', 'Orus'].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </label>
      </div>
      <label className="check">
        <input
          type="checkbox"
          checked={p.auto}
          onChange={(e) => set({ ...p, auto: e.target.checked })}
        />
        Yanıtları otomatik seslendir
      </label>
      <label>
        Ses kaynağı
        <select
          value={p.cloud ? 'cloud' : 'browser'}
          onChange={(e) => set({ ...p, cloud: e.target.value === 'cloud' })}
        >
          <option value="browser">Cihaz sesi · ücretsiz</option>
          <option value="cloud">OpenRouter · ücretli</option>
        </select>
      </label>
      {state.tools.includes('voice') && (
        <button
          type="button"
          className="primary"
          onClick={() => (audioBusy ? stopAudio() : preview(p))}
        >
          {audioBusy ? 'Sesi durdur' : 'Sesi dene'}
        </button>
      )}
      <p>
        Sesli sohbette kısa bir duraklamadan sonra kayıt OpenRouter’a gider. Son üç sohbet turu o
        görüşmede hatırlanır. Yanıt okununca mikrofon tekrar açılır. F4 görüşmeyi bitirir. Windows cihaz
        sesi ücretsizdir. OpenRouter sesi seçersen yanıtın ilk 1200 karakteri buluta gönderilir.
      </p>
      <details>
        <summary>Açık araçlar</summary>
        <p>{state.tools.join(' · ')}</p>
      </details>
      <div className="actions">
        <button className="primary">
          <Check />
          Kaydet
        </button>
        {!state.envKey && state.configured && (
          <button
            type="button"
            onClick={() => {
              if (confirm('Kayıtlı anahtar silinsin mi?')) void submit(true)
            }}
          >
            Anahtarı sil
          </button>
        )}
      </div>
    </form>
  )
}
function Schedule({ send, close }: Props) {
  const [text, set] = useState(''),
    [date, when] = useState(''),
    [interval, repeat] = useState('0')
  return (
    <form
      onSubmit={async (e) => {
        e.preventDefault()
        await send(text, date ? new Date(date).getTime() / 1000 : 0, Number(interval))
          .then(close)
          .catch(() => {})
      }}
    >
      <label>
        Komut
        <textarea
          required
          maxLength={4000}
          placeholder="/hatırlat Toplantı"
          value={text}
          onChange={(e) => set(e.target.value)}
        />
      </label>
      <label>
        Başlangıç (boşsa hemen)
        <input type="datetime-local" value={date} onChange={(e) => when(e.target.value)} />
      </label>
      <label>
        Tekrar
        <select value={interval} onChange={(e) => repeat(e.target.value)}>
          <option value="0">Bir kez</option>
          <option value="900">15 dakikada bir</option>
          <option value="3600">Saatlik</option>
          <option value="86400">Günlük</option>
        </select>
      </label>
      <p>Sunucu kapalıyken süresi geçen görevler bir sonraki açılışta çalışır.</p>
      <button className="primary">Görev oluştur</button>
    </form>
  )
}
type Note = { id?: number; kind: string; text: string; indexed?: boolean }
function Memory({ fail }: Actions) {
  const empty = { text: '', kind: 'note' }
  const [notes, list] = useState<Note[]>([]),
    [note, set] = useState<Note>(empty),
    [q, search] = useState(''),
    [hits, show] = useState<string[]>([])
  const refresh = () => api('memory').then(list).catch(fail)
  useEffect(() => {
    void refresh()
  }, [])
  return (
    <>
      <form
        onSubmit={async (e) => {
          e.preventDefault()
          try {
            await api('memory', note)
            set(empty)
            show([])
            await refresh()
          } catch (e) {
            fail(e)
          }
        }}
      >
        <label>
          Bilgi
          <textarea
            maxLength={1200}
            value={note.text}
            required
            onChange={(e) => set({ ...note, text: e.target.value })}
          />
        </label>
        <div className="actions">
          <select value={note.kind} onChange={(e) => set({ ...note, kind: e.target.value })}>
            <option value="note">Not</option>
            <option value="project">Proje</option>
            <option value="preference">Tercih</option>
          </select>
          <button className="primary">Kaydet</button>
        </div>
      </form>
      <div className="actions">
        <input
          placeholder="Hafızada ara"
          value={q}
          onChange={(e) => {
            search(e.target.value)
            show([])
          }}
        />
        <button
          disabled={!q || !notes.length}
          onClick={() => {
            if (
              confirm(
                'Sorgu ve en yeni 32 kayıttan vektörü eksik olanlar OpenRouter’a gidecek. Bir ücretli çağrıyı onaylıyor musun?',
              )
            )
              api('semantic', { text: q, approved: true }).then(show).catch(fail)
          }}
        >
          Anlamsal ara
        </button>
      </div>
      {hits.length > 0 && <pre>{hits.join('\n')}</pre>}
      {notes
        .filter((n) => n.text.toLocaleLowerCase('tr').includes(q.toLocaleLowerCase('tr')))
        .map((n) => (
          <div className="row" key={n.id}>
            <span>{n.text}</span>
            <button title="Düzenle" onClick={() => set(n)}>
              <PenLine />
            </button>
            <button
              title="Sil"
              onClick={() => {
                if (confirm('Bu kayıt silinsin mi?'))
                  api('memory/' + n.id, {}, 'DELETE')
                    .then(() => {
                      show([])
                      set(empty)
                      return refresh()
                    })
                    .catch(fail)
              }}
            >
              <Trash2 />
            </button>
          </div>
        ))}
      {!notes.length && <p>Henüz kayıt yok.</p>}
    </>
  )
}
function Logs({ fail }: Actions) {
  const [events, list] = useState<{ job: number; time: number; event: string }[]>([])
  useEffect(() => {
    api('events').then(list).catch(fail)
  }, [])
  return (
    <>
      {!events.length && <p>Henüz işlem yok.</p>}
      {events.map((e, i) => (
        <div className="row" key={i}>
          <small>{time(e.time)}</small>
          <span>{e.event}</span>#{e.job}
        </div>
      ))}
    </>
  )
}
export function Panels(props: Props) {
  const { panel, close, state, fill, fail } = props
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const d = ref.current!
    d.showModal()
    return () => d.close()
  }, [])
  return (
    <dialog
      ref={ref}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close()
      }}
    >
      <article>
        <h2>
          {titles[panel]}
          <button title="Kapat" onClick={close}>
            <X />
          </button>
        </h2>
        {props.error && (
          <p className="danger" role="alert">
            {props.error}
          </p>
        )}
        {panel === 'settings' && <Settings {...props} />}
        {panel === 'schedule' && <Schedule {...props} />}
        {panel === 'tasks' && (
          <>
            {!state.jobs.length && <p>Henüz görev yok.</p>}
            {state.jobs.map((j) => (
              <section className="entry" key={j.id}>
                <small>
                  #{j.id} · {labels[j.status]} · {new Date(j.due * 1000).toLocaleString('tr-TR')}
                  {j.repeat ? ' · ' + j.repeat / 60 + ' dk arayla' : ''}
                </small>
                <pre>{j.text}</pre>
                <p>{j.plan.map((s) => s.tool).join(' → ')}</p>
                {j.error && <p className="danger">{j.error}</p>}
                {!!j.outputs.length && (
                  <details>
                    <summary>Sonuçlar</summary>
                    <pre>{j.outputs.join('\n')}</pre>
                  </details>
                )}
                <JobActions j={j} fail={fail} />
              </section>
            ))}
          </>
        )}
        {panel === 'memory' && <Memory {...props} />}
        {panel === 'logs' && <Logs {...props} />}
        {panel === 'help' && (
          <>
            <p>
              Komutu seçip düzenle. Eğik çizgiyle başlayan komutları ayrı satırlarda birleştirebilirsin.
            </p>
            <p>
              Müzik aç komutu önce Spotify oturumunu dener. Oturum yoksa YouTube’da lo-fi yayını açar.
            </p>
            {[
              '/sistem',
              '/saat',
              '/rapor',
              '/hatırla Türkçe yanıtları tercih ediyorum',
              '/bul Türkçe',
              '/ara',
              '/yaz not.txt | Merhaba',
              '/oku not.txt',
              '/haber',
              '/github fastapi/fastapi',
              '/aç notepad',
              'İndirilenleri aç',
              'Masaüstündeki Projeler klasörünü aç',
              '/klasör Belgeler',
              'Arka planda ne açık?',
              'Hangi sekmeler açık?',
              'Ekranı analiz et',
              'Windows ayarlarını aç',
              'Ses ayarlarını aç',
              'Çöp kutusunu temizle',
              'Müzik aç',
              'Spotify’dan müzik aç',
              'YouTube’dan müzik aç',
              '/web youtube uzay',
              '/terminal python --version',
              '/kod örnek.py | Merhaba yazdır',
              '/sor Evren nasıl oluştu?',
            ].map((s) => (
              <button
                className="row"
                key={s}
                onClick={() => {
                  fill(s)
                  close()
                }}
              >
                {s}
              </button>
            ))}
          </>
        )}
      </article>
    </dialog>
  )
}
