import { useEffect, useRef } from 'react'
import { timeline, type Job, type Role } from '../inspection/model'
import { useSession, current, type RecordEntry } from '../inspection/store'

export type Selection = Role | 'car'
export default function Garage({
  onSelect,
  record,
}: {
  onSelect: (actor: Selection) => void
  record?: RecordEntry
}) {
  const host = useRef<HTMLDivElement>(null)
  const select = useRef(onSelect)
  select.current = onSelect
  const liveRecord = useRef(record)
  liveRecord.current = record
  useEffect(() => {
    let disposed = false
    let game: import('phaser').Game | undefined
    let previousJob: Job | undefined
    let events: ReturnType<typeof timeline> = []
    void import('./scene').then(({ createGarage }) => {
      if (!disposed && host.current)
        game = createGarage(
          host.current,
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
            if (previousJob !== record.job) {
              previousJob = record.job
              events = timeline(record.job)
            }
            return { ...record, events, playing: state.playing, speed: state.speed }
          },
        )
    })
    return () => {
      disposed = true
      game?.destroy(true)
    }
  }, [])
  return (
    <div
      className="garage-canvas"
      ref={host}
      role="img"
      aria-busy="true"
      aria-label="Interactive pixel-art workshop with a teal car in the central bay. Garage controls are also available in the crew roster and job summary."
    />
  )
}
