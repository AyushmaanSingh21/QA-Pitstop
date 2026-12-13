import { specialists, type Specialist } from '../inspection/model'
import type { Playground } from '../garage/floorMap'

export type Project = { id: string; name: string; url: string; goal: string; journey: string }
export type Profile = {
  name: string
  chief: string
  detail: 'developer' | 'simple'
  roles: Specialist[]
  step: number
  onboarded: boolean
  intent: 'sample' | 'project'
  quiet: boolean
  projects: Project[]
  selected: string
  folder: string
}
const key = 'pitstop.station.v1'
const initial: Profile = {
  name: 'My workshop',
  chief: 'Crew Chief',
  detail: 'developer',
  roles: [...specialists],
  step: 0,
  onboarded: false,
  intent: 'sample',
  quiet: false,
  projects: [],
  selected: '',
  folder: '',
}
export function readProfile(): Profile {
  try {
    return { ...initial, ...JSON.parse(localStorage.getItem(key) || '{}') }
  } catch {
    return { ...initial }
  }
}
export function writeProfile(value: Profile) {
  localStorage.setItem(key, JSON.stringify(value))
}
export function theme(): Playground {
  return localStorage.getItem('pitstop.playground') === 'pit-lane' ? 'pit-lane' : 'old-garage'
}
export function selectTheme(value: Playground) {
  localStorage.setItem('pitstop.playground', value)
}
export function localTarget(raw: string) {
  try {
    const u = new URL(raw)
    return u.protocol === 'http:' &&
      ['127.0.0.1', 'localhost', '[::1]'].includes(u.hostname) &&
      !u.username &&
      !u.password &&
      !raw.includes('?') &&
      !raw.includes('#')
      ? u.href
      : ''
  } catch {
    return ''
  }
}
export const duties: Record<Specialist, { tool: string; checks: string; needs: string }> = {
  wrench: {
    tool: 'Playwright · DOM assertions',
    checks: 'Document load, button behavior and declared business rules.',
    needs: 'An expected heading for a button or visible test IDs for a business rule.',
  },
  polish: {
    tool: 'Chromium · axe-core',
    checks: '375px and 1440px viewport overflow and image alternatives.',
    needs: 'A reachable document. Screenshot evidence is optional.',
  },
  scout: {
    tool: 'Playwright · navigation',
    checks: 'Follow an approved link and verify its destination and heading.',
    needs: 'A link name, same-origin path and expected heading.',
  },
  locksmith: {
    tool: 'Playwright · HTTP probes · project scan',
    checks: 'Exposed keys and files, CORS, headers, auth, injection and rate limits on the full check-up.',
    needs: 'The full check-up. A project folder adds source, git history and database rule checks.',
  },
}
export type Readiness = { name: string; ok: boolean; detail: string }
export type IntakeDefaults = {
  project?: Project
  folder?: string
  roles: Specialist[]
  theme: Playground
  quiet: boolean
  chief: string
  detail: Profile['detail']
}
export const desktop = (
  window as Window & {
    pitstopDesktop?: {
      intake: (defaults?: IntakeDefaults) => Promise<void>
      diagnostics: () => Promise<Readiness[]>
      folder: () => Promise<string>
      defaults: () => Promise<IntakeDefaults | null>
      home: () => Promise<void>
      testProvider: (o: { model: string; key: string; budget: number }) => Promise<string>
      saveProvider: (o: { model: string; key: string; budget: number }) => Promise<void>
    }
  }
).pitstopDesktop
export async function readiness(): Promise<Readiness[]> {
  const items: Readiness[] = []
  try {
    localStorage.setItem('pitstop.write-check', 'ok')
    localStorage.removeItem('pitstop.write-check')
    items.push({ name: 'Workshop storage', ok: true, detail: 'Preference write succeeded' })
  } catch {
    items.push({ name: 'Workshop storage', ok: false, detail: 'Local storage is unavailable' })
  }
  if (desktop) items.push(...(await desktop.diagnostics()))
  else items.push({ name: 'Browser sample', ok: true, detail: 'Recorded playback on this device' })
  return items
}
