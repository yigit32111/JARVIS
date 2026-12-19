import {
  Activity,
  Cpu,
  MemoryStick,
  Microchip,
  ClipboardList,
  Plus,
  ChevronRight,
  Layers3,
} from 'lucide-react'
import { active, labels, time, type Metric, type Job } from './data'
export function trace(values: number[]) {
  const points = values.map(
    (v, i) =>
      (i * 210) / Math.max(1, values.length - 1) + ',' + (41 - Math.max(0, Math.min(100, v)) * 0.38),
  )
  return points.length > 1
    ? points.join(' ')
    : '0,' + (41 - values[0] * 0.38) + ' 210,' + (41 - values[0] * 0.38)
}
export function Telemetry({
  history,
  jobs,
  open,
}: {
  history: Metric[]
  jobs: Job[]
  open: (id: string) => void
}) {
  const m = history.at(-1),
    tasks = jobs.filter(active)
  return (
    <aside className="telemetry">
      <section className="panel stats">
        <h2>
          <Activity />
          Sistem durumu<span className="bars">///</span>
        </h2>
        {(['cpu', 'ram', 'gpu'] as const).map((key, i) => {
          const Icon = [Cpu, MemoryStick, Microchip][i]
          const values = history.map((x) => x[key]).filter((x): x is number => x !== null)
          const points = trace(values.length ? values : [0])
          return (
            <div
              className={'metric ' + key}
              key={key}
              title={key === 'gpu' ? m?.gpuName : key === 'ram' ? m?.ramGB + ' GB' : ''}
            >
              <div>
                <Icon />
                {key.toUpperCase()}
                <strong>
                  {m?.[key] == null ? '—' : Math.round(m[key])}
                  <small>{m?.[key] != null ? '%' : ''}</small>
                </strong>
              </div>
              <svg viewBox="0 0 210 45" preserveAspectRatio="none" aria-hidden="true">
                <defs>
                  <linearGradient id={key} x1="0" y1="0" x2="0" y2="1">
                    <stop stopColor="currentColor" stopOpacity=".28" />
                    <stop offset="1" stopColor="currentColor" stopOpacity=".01" />
                  </linearGradient>
                </defs>
                <path d="M0 7 H210 M0 24 H210 M0 41 H210" stroke="#163345" strokeDasharray="2 4" />
                {m?.[key] != null && (
                  <>
                    <polygon points={'0,45 ' + points + ' 210,45'} fill={'url(#' + key + ')'} />
                    <polyline
                      points={points}
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="1.6"
                      vectorEffect="non-scaling-stroke"
                    />
                  </>
                )}
              </svg>
            </div>
          )
        })}
        <div className="disk">
          Disk kullanımı <b>{m ? m.disk + '%' : '—'}</b>
        </div>
      </section>
      <section className="panel tasks">
        <h2>
          <ClipboardList />
          Aktif görevler<span className="count">{tasks.length}</span>
          <button title="Görev ekle" onClick={() => open('schedule')}>
            <Plus />
          </button>
        </h2>
        <div className="taskbody">
          {tasks.slice(0, 3).map((j) => (
            <button className="row" key={j.id} onClick={() => open('tasks')}>
              <span>{j.text}</span>
              <small>{j.due > Date.now() / 1000 ? time(j.due) : labels[j.status]}</small>
            </button>
          ))}
          {!tasks.length && (
            <div className="empty">
              <Layers3 />
              Aktif görev yok
            </div>
          )}
        </div>
        <button className="all" onClick={() => open('tasks')}>
          Tüm görevler <ChevronRight />
        </button>
      </section>
    </aside>
  )
}
