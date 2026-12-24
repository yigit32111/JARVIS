import { useEffect, useRef, useState } from 'react'
import { Camera, RotateCw, Monitor, PanelsTopLeft } from 'lucide-react'
import { api, type Job } from './data'

export function InspectButtons({
  tools,
  enabled,
  submit,
}: {
  tools: string[]
  enabled: boolean
  submit: (text: string) => void
}) {
  if (!tools.includes('overview') && !tools.includes('vision')) return null
  return (
    <div className="inspect-tools">
      {tools.includes('overview') && (
        <button disabled={!enabled} onClick={() => submit('Arka planda ne açık?')}>
          <PanelsTopLeft />
          Pencereler ve sekmeler
        </button>
      )}
      {tools.includes('vision') && (
        <button disabled={!enabled} onClick={() => submit('Ekranı analiz et')}>
          <Monitor />
          Ekran analizi
        </button>
      )}
    </div>
  )
}

export function LocalWindows({ items }: { items: NonNullable<Job['windows']> }) {
  if (!items.length) return null
  return (
    <div className="local-windows">
      {items.map((win, i) => (
        <section key={i}>
          <strong>{win.app}</strong>{' '}
          <small>{win.focused ? 'Önde' : win.minimized ? 'Küçültüldü' : ''}</small>
          {win.tabs.length > 0 && (
            <ol>
              {win.tabs.map((title, k) => (
                <li key={k}>{title}</li>
              ))}
            </ol>
          )}
          {win.partial && <small>Tarayıcı tüm sekmeleri göstermiyor.</small>}
        </section>
      ))}
      <small>Başlıklar bu oturumda 3 dakika görünür.</small>
    </div>
  )
}

export function ScreenPreview({ id, fail }: { id: number; fail: (error: unknown) => void }) {
  const [left, setLeft] = useState(0)
  const [shot, setShot] = useState<{ image: string; token: string }>()
  const [busy, setBusy] = useState(false)
  const dialog = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    if (!left) return
    const timer = setTimeout(() => setLeft(left - 1), 1000)
    return () => clearTimeout(timer)
  }, [left])
  useEffect(() => {
    if (!shot) return
    const timer = setTimeout(() => {
      dialog.current?.close()
      setShot(undefined)
    }, 90000)
    return () => clearTimeout(timer)
  }, [shot])
  async function capture() {
    setShot(undefined)
    setLeft(3)
    setBusy(true)
    try {
      await new Promise((resolve) => setTimeout(resolve, 3000))
      const data = await api('screen/' + id, {})
      if (!data.image) throw Error('Ekran yakalanamadı.')
      setShot(data)
    } catch (e) {
      fail(e)
    } finally {
      setBusy(false)
      setLeft(0)
    }
  }
  const approve = async () => {
    if (!shot) return
    setBusy(true)
    try {
      await api('jobs/' + id + '/approve', { token: shot.token })
    } catch (e) {
      fail(e)
      setShot(undefined)
    } finally {
      setBusy(false)
    }
  }
  const src = shot ? 'data:image/jpeg;base64,' + shot.image : ''
  return (
    <div className="screen-preview">
      <p>
        Yakalamayı başlatıp 3 saniye içinde ana ekranda incelemek istediğin pencereye geç. Yalnızca
        onayladığın kare OpenRouter’a gider.
      </p>
      {shot && (
        <>
          <button className="thumbnail" onClick={() => dialog.current?.showModal()}>
            <img src={src} alt="Önizlemeyi büyüt" />
          </button>
          <dialog ref={dialog} className="full-frame">
            <img src={src} alt="Ana ekran önizlemesi" />
            <button onClick={() => dialog.current?.close()}>Önizlemeyi kapat</button>
          </dialog>
          <button className="primary" disabled={busy} onClick={() => void approve()}>
            Bu kareyi gönder ve analiz et
          </button>
        </>
      )}
      <button disabled={busy} onClick={() => void capture()}>
        {shot ? <RotateCw /> : <Camera />}
        {left ? left + ' sn sonra yakalanacak' : shot ? 'Tekrar yakala' : 'Önizleme al'}
      </button>
    </div>
  )
}
