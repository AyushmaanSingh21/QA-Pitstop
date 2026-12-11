import { useEffect, useRef, useState } from 'react'
import { playgrounds, type Playground } from './floorMap'
import { timeline, type Job, type Role } from '../inspection/model'
import { useSession, current, type RecordEntry } from '../inspection/store'

export type Selection = Role | 'car'
const preference = 'pitstop.playground'
function initialTheme(): Playground {
  try {
    return localStorage.getItem(preference) === 'pit-lane' ? 'pit-lane' : 'old-garage'
  } catch {
    return 'old-garage'
  }
}
export default function Garage({
  onSelect,
  idle = false,
  record,
}: {
  onSelect: (actor: Selection) => void
  idle?: boolean
  record?: RecordEntry
}) {
  const host = useRef<HTMLDivElement>(null)
  const [theme, setTheme] = useState<Playground>(initialTheme)
  const [status, setStatus] = useState<'loading' | 'ready' | 'error'>('loading')
  const [retry, setRetry] = useState(0)
  const select = useRef(onSelect)
  select.current = onSelect
  const liveRecord = useRef(record)
  liveRecord.current = record
  useEffect(() => {
    const controller = new AbortController()
    let previousJob: Job | undefined
    let events: ReturnType<typeof timeline> = []
    void import('./scene')
      .then(async ({ createGarage }) => {
        if (!controller.signal.aborted && host.current) {
          await createGarage(
            host.current,
            theme,
            (actor) => select.current(actor),
            () => {
              const live = liveRecord.current
              if (live?.live)
                return {
                  ...live,
                  events: live.live.events,
                  playing: live.live.status === 'running',
                  speed: 1,
                }
              const state = useSession.getState()
              const record = current(state)
              if (idle) return { ...record, elapsed: 0, events: [], playing: false, speed: 1 }
              if (previousJob !== record.job) {
                previousJob = record.job
                events = timeline(record.job)
              }
              return { ...record, events, playing: state.playing, speed: state.speed }
            },
            controller.signal,
          )
          if (!controller.signal.aborted) setStatus('ready')
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) setStatus('error')
      })
    return () => controller.abort()
  }, [theme, retry, idle])
  return (
    <div className="stage">
      <label className="playground-picker">
        Playground
        <select
          aria-label="Playground"
          value={theme}
          onChange={(event) => {
            const next = event.target.value as Playground
            if (next === theme) return
            try {
              localStorage.setItem(preference, next)
            } catch {
              /* Session selection still works. */
            }
            setStatus('loading')
            setTheme(next)
          }}
        >
          {Object.entries(playgrounds).map(([id, item]) => (
            <option key={id} value={id}>
              {item.name}
            </option>
          ))}
        </select>
      </label>
      <div
        className="garage-canvas"
        ref={host}
        role="img"
        aria-busy={status === 'loading'}
        aria-label={
          playgrounds[theme].name +
          '. Select the car or a crew member. Keyboard controls are available in the roster and job summary.'
        }
      />
      {status === 'error' && (
        <div className="floor-error" role="status">
          The playground could not load. Crew tasks and the service report are available.
          <button
            className="secondary"
            onClick={() => {
              setStatus('loading')
              setRetry((n) => n + 1)
            }}
          >
            Retry floor
          </button>
        </div>
      )}
    </div>
  )
}
