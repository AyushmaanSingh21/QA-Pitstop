import { create } from 'zustand'
import { createJSONStorage, persist } from 'zustand/middleware'
import { sample, timeline, type Check, type InspectionEvent, type Job } from './model'

export type RecordEntry = {
  job: Job
  elapsed: number
  cancelled: boolean
  live?: {
    events: InspectionEvent[]
    assignments: Pick<Check, 'id' | 'owner' | 'title' | 'expected'>[]
    planned: number
    status: 'running' | 'completed' | 'failed' | 'cancelled'
    verdict: string
  }
}
type Store = {
  records: RecordEntry[]
  active: string
  playing: boolean
  speed: number
  toggle: () => void
  tempo: () => void
  advance: (seconds: number) => void
  start: (draft: Omit<Job, 'id' | 'created'>) => void
  select: (id: string) => void
  cancel: () => void
}
export function duration(job: Job) {
  return timeline(job).at(-1)!.at + 3
}
export const current = (s: Pick<Store, 'records' | 'active'>) =>
  s.records.find((r) => r.job.id === s.active) ?? s.records[0]

export const useSession = create<Store>()(
  persist(
    (set, get) => ({
      active: sample.id,
      records: [{ job: { ...sample, created: Date.now() }, elapsed: 25, cancelled: false }],
      playing: false,
      speed: 1,
      toggle: () =>
        set((s) => {
          const r = current(s)
          return r.cancelled || r.elapsed >= duration(r.job) ? {} : { playing: !s.playing }
        }),
      tempo: () => set((s) => ({ speed: s.speed === 1 ? 2 : s.speed === 2 ? 4 : 1 })),
      advance: (seconds) => {
        const state = get()
        if (!state.playing) return
        const r = current(state)
        const end = duration(r.job)
        const elapsed = Math.min(end, r.elapsed + seconds * state.speed)
        set({
          records: state.records.map((row) => (row === r ? { ...r, elapsed } : row)),
          playing: elapsed < end,
        })
      },
      start: (draft) =>
        set((s) => {
          const id =
            'PS-' +
            String(Math.max(104, ...s.records.map((r) => Number(r.job.id.slice(3)))) + 1).padStart(
              4,
              '0',
            )
          const job = { ...draft, id, created: Date.now() }
          return {
            records: [{ job, elapsed: 0, cancelled: false }, ...s.records],
            active: id,
            playing: true,
            speed: 1,
          }
        }),
      select: (id) =>
        set((s) => (s.records.some((r) => r.job.id === id) ? { active: id, playing: false } : {})),
      cancel: () =>
        set((s) => ({
          records: s.records.map((r) => (r.job.id === s.active ? { ...r, cancelled: true } : r)),
          playing: false,
        })),
    }),
    {
      name: 'pitstop-workshop-v1',
      storage: createJSONStorage(() => localStorage),
      partialize: ({ records, active }) => ({ records, active }),
    },
  ),
)
