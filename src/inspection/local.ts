import type { Check, InspectionEvent } from './model'
import type { RecordEntry } from './store'

export type Oracle = {
  version: 1
  id: string
  title: string
  requirement: string
  source: 'approved_business_rule' | 'specification' | 'regression_test' | 'technical_invariant'
  severity?: 'High' | 'Medium' | 'Low'
  steps: { action: string }[]
  assertions: unknown[]
}

export function oracleSummary(oracle: Oracle, replay: Suite['replay_state']): string {
  const mutates = oracle.steps.some(step => step.action === 'click' || step.action === 'fill')
  return `${oracle.title} (${oracle.source.replaceAll('_', ' ')}, v${oracle.version}): ${oracle.requirement}. ` +
    `${oracle.steps.length} steps, ${oracle.assertions.length} assertions` +
    (mutates ? `; changes page state, replay state ${replay ?? 'unknown'}.` : '; read-only.')
}

export type Suite = {
  mechanics?: import('./model').Specialist[]
  oracles?: Oracle[]
  product_oracle?: {version:1; requirement:string; unit_price:string; quantity:string; subtotal:string} | null
  replay_state?: 'unknown' | 'stateless_fixture'
  name: string
  url: string
  goal: string
  screenshots: boolean
  action: { button: string; heading: string } | null
  journeys: { persona: string; link: string; heading: string; path: string }[]
}
export type Config = { suite: Suite; origin: string; hosted_ai: boolean }
type PageGraph = {
  pages: { entry: string; linked_paths: string[] }[]
  unavailable: string[]
  unreached: string[]
}

export function coverageLines(graph: PageGraph): string[] {
  return [
    ...graph.pages.map(page => page.entry + (page.linked_paths.length ? ' links to ' + page.linked_paths.join(', ') : ' (no approved outgoing links)')),
    ...graph.unavailable.map(path => path + ' (could not inspect)'),
    ...graph.unreached.map(path => path + ' (unreached)'),
  ]
}

export type LiveReport = {
  discovery?: { page_graph?: PageGraph }
  job_id: string
  suite: Suite
  scope: string
  goal: string
  verdict: string
  counts: Record<string, number>
  checks: Check[]
  duration_seconds: number
}
export type Row = {
  id: string
  suite: Suite
  plan: Pick<Check, 'id' | 'owner' | 'title' | 'expected'>[]
  started: number
  seq: number
  status: NonNullable<RecordEntry['live']>['status']
}
export type LiveEvent = InspectionEvent & { job_id: string; timestamp: string }
export type JobSnapshot = Row & { events: LiveEvent[]; report: LiveReport }

export function localClient(token: string) {
  async function request(path: string, body?: unknown) {
    const response = await fetch('/api/' + path, {
      method: body === undefined ? 'GET' : 'POST',
      cache: 'no-store',
      headers: {
        Authorization: 'Bearer ' + token,
        ...(body === undefined ? {} : { 'Content-Type': 'application/json' }),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
    if (!response.ok) {
      const data = await response.json().catch(() => ({}))
      throw Error(
        typeof data.detail === 'string'
          ? data.detail
          : 'Local runner request failed (' + response.status + ').',
      )
    }
    return response
  }
  return {
    async json<T>(path: string, body?: unknown): Promise<T> {
      return (await request(path, body)).json()
    },
    async reproduction(id: string, oracle: string) {
      const script = await (await request('jobs/' + id + '/reproductions/' + encodeURIComponent(oracle))).text()
      download('reproduce-' + oracle + '.py', script, 'text/x-python')
    },
    async evidence(id: string, name: string) {
      return (await request('jobs/' + id + '/evidence/' + encodeURIComponent(name))).blob()
    },
    subscribe(id: string, after: number, onEvent: (event: LiveEvent) => void, onClose: () => void) {
      const socket = new WebSocket('ws://' + location.host + '/ws/jobs/' + id)
      socket.onopen = () => socket.send(JSON.stringify({ token, after_seq: after }))
      socket.onmessage = (e) => onEvent(JSON.parse(e.data))
      socket.onclose = onClose
      return () => {
        socket.onclose = null
        socket.onmessage = null
        if (socket.readyState === WebSocket.CONNECTING) socket.onopen = () => socket.close()
        else socket.close()
      }
    },
  }
}

export function liveRecord(s: JobSnapshot, elapsed: number): RecordEntry {
  return {
    job: {
      id: s.id,
      name: s.suite.name,
      url: s.suite.url,
      created: s.started * 1000,
      description: 'Local Chromium inspection',
      goals: s.suite.goal,
      fixture: 'local',
      roles: [...new Set(s.plan.map((c) => c.owner))],
    },
    elapsed,
    cancelled: s.status === 'cancelled',
    live: { status: s.status, verdict: s.report.verdict, assignments: s.plan, planned: s.plan.length, events: s.events },
  }
}

export function exportReport(report: LiveReport) {
  const lines = [
    '# Local service report',
    report.job_id,
    report.scope,
    report.goal,
    '',
    'Verdict: ' + report.verdict,
    Object.entries(report.counts)
      .map(([k, v]) => v + ' ' + k)
      .join(' · '),
    '',
  ]
  if (report.discovery?.page_graph)
    lines.push('## Route coverage', ...coverageLines(report.discovery.page_graph).map(line => '- ' + line), '')
  for (const check of report.checks) {
    lines.push(
      '## ' + check.title,
      check.result + ' · ' + check.verification,
      'Expected: ' + check.expected,
      'Observed: ' + check.actual,
      ...check.steps.map((s, i) => i + 1 + '. ' + s),
    )
    for (const [i, o] of (check.attempts ?? []).entries())
      lines.push(
        'Attempt ' +
          (i + 1) +
          ': ' +
          o.status +
          ' — ' +
          o.actual +
          (o.screenshot ? ' (artifact ' + o.screenshot + ')' : ''),
      )
    lines.push('')
  }
  download(report.job_id + '-report.md', lines.join('\n'), 'text/markdown')
}

export function exportSuite(report: LiveReport) {
  download(report.job_id + '-suite.json', JSON.stringify(report.suite, null, 2), 'application/json')
}

function download(filename: string, content: string, type: string) {
  const url = URL.createObjectURL(new Blob([content], { type }))
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
