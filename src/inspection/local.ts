import type { Check, InspectionEvent } from './model'
import type { RecordEntry } from './store'

export type Oracle = {
  version: 1
  id: string
  title: string
  requirement: string
  source: 'approved_business_rule' | 'specification' | 'regression_test' | 'technical_invariant' | 'user_goal'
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
  /** "full" adds security, reliability, accessibility and performance checks. */
  catalogue?: 'basic' | 'full'
  /** 0 observe, 1 interact, 2 submit test data, 3 active security probes. */
  tier?: 0 | 1 | 2 | 3
  use_project?: boolean
  agents?: boolean
  protected_paths?: string[]
  proposed?: Oracle[]
}
export type CrewInfo = { provider: string; model: string; chief_model: string; vision: boolean }
export type Config = {
  suite: Suite
  origin: string
  hosted_ai: boolean
  crew?: CrewInfo | null
  project?: string | null
}
export const tiers = [
  { value: 0, label: 'Observe only', detail: 'Read pages and headers. Never clicks or types.' },
  { value: 1, label: 'Interact', detail: 'Click buttons and links, type into search boxes. Never submits forms.' },
  { value: 2, label: 'Submit test data', detail: 'Submit forms with obvious test values. Use a local or staging database.' },
  { value: 3, label: 'Security probes', detail: 'Also sends quotes and HTML into forms and 12 rapid sign-in attempts. Test data only.' },
] as const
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

export type Readiness = { label: 'Ready to ship' | 'Not yet' | "Couldn't tell"; reason: string; blockers: string[] }
export type AgentNote = { role: string; title: string; detail: string; kind: string; where: string }
export type CrewSummary = { headline: string; explanations: { check_id: string; explanation: string }[]; written_by: string }
export type LiveReport = {
  discovery?: { page_graph?: PageGraph }
  job_id: string
  suite: Suite
  scope: string
  goal: string
  status?: string
  verdict: string
  counts: Record<string, number>
  checks: Check[]
  duration_seconds: number
  readiness?: Readiness
  manual?: { title: string; detail: string }[]
  notes?: AgentNote[]
  questions?: { role: string; question: string }[]
  agent_views?: { role: string; screenshot: string; message: string }[]
  summary?: CrewSummary | null
  project?: { name?: string; stack?: string[] } | null
  model_usage?: Record<string, unknown>[]
  fix_prompt?: string
}

const ORDER: Record<string, number> = { High: 0, Medium: 1, Low: 2 }
/** Group checks the way the report reads: what to fix, what to look at, what was covered. */
export function groupChecks(checks: Check[]) {
  const by = (c: Check) => c.confidence ?? (c.result === 'failed' ? 'Confirmed twice' : c.result === 'passed' ? 'Passed' : "Couldn't test")
  const severity = (a: Check, b: Check) => (ORDER[a.severity ?? 'Medium'] ?? 3) - (ORDER[b.severity ?? 'Medium'] ?? 3)
  return {
    fix: checks.filter(c => c.result === 'failed').sort(severity),
    seenOnce: checks.filter(c => by(c) === 'Seen once'),
    review: checks.filter(c => by(c) === 'Needs your review'),
    untested: checks.filter(c => by(c) === "Couldn't test"),
    passed: checks.filter(c => c.result === 'passed'),
    notApplicable: checks.filter(c => c.result === 'not_applicable'),
  }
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

export function reportLines(report: LiveReport): string[] {
  const lines = ['# PitStop QA report: ' + report.suite.name, '', report.scope, 'Goal: ' + report.goal, '']
  if (report.readiness)
    lines.push('## Ready to deploy? ' + report.readiness.label, report.readiness.reason, 'Engine verdict: ' + report.verdict, '')
  else lines.push('Verdict: ' + report.verdict, '')
  lines.push(Object.entries(report.counts).map(([k, v]) => v + ' ' + k.replace('_', ' ')).join(' · '), '')
  if (report.summary) {
    lines.push('## Crew Chief summary', '_Written by ' + report.summary.written_by + '. It explains results; it never changes them._', '',
      report.summary.headline, '', ...report.summary.explanations.map(e => '- **' + e.check_id + '**: ' + e.explanation), '')
  }
  const groups = groupChecks(report.checks)
  const section = (title: string, list: Check[]) => {
    if (!list.length) return
    lines.push('## ' + title, '')
    for (const check of list) {
      lines.push('### ' + check.title, [check.severity, check.confidence ?? check.result].filter(Boolean).join(' · '),
        'Expected: ' + check.expected, 'Observed: ' + check.actual)
      if (check.details?.length) lines.push('Where:', ...check.details.slice(0, 10).map(d => '- ' + d))
      if (check.why) lines.push('Why it matters: ' + check.why)
      if (check.fix) lines.push('How to fix: ' + check.fix)
      for (const [i, o] of (check.attempts ?? []).entries())
        lines.push('Attempt ' + (i + 1) + ': ' + o.status + ' — ' + o.actual + (o.screenshot ? ' (artifact ' + o.screenshot + ')' : ''))
      lines.push('')
    }
  }
  section('Fix these', groups.fix)
  section('Probably broken (seen once)', groups.seenOnce)
  section('Needs your review', groups.review)
  section("Couldn't test", groups.untested)
  if (groups.passed.length) lines.push('## Passed', ...groups.passed.map(c => '- ' + c.title + ': ' + c.actual), '')
  if (groups.notApplicable.length)
    lines.push('## Not applicable', ...groups.notApplicable.map(c => '- ' + c.title + ': ' + c.actual), '')
  if (report.notes?.length)
    lines.push('## Crew notes', ...report.notes.map(n => '- ' + n.role + ': **' + n.title + '** ' + n.detail + (n.where ? ' (' + n.where + ')' : '')), '')
  if (report.questions?.length) lines.push('## Questions for you', ...report.questions.map(q => '- ' + q.question), '')
  if (report.manual?.length) lines.push('## Before deploying, also check', ...report.manual.map(m => '- [ ] ' + m.title + ': ' + m.detail), '')
  if (report.discovery?.page_graph)
    lines.push('## Route coverage', ...coverageLines(report.discovery.page_graph).map(line => '- ' + line), '')
  if (report.fix_prompt) lines.push('## Prompt for your AI coding assistant', '', '```text', report.fix_prompt.trimEnd(), '```', '')
  return lines
}

export function exportReport(report: LiveReport) {
  download(report.job_id + '-report.md', reportLines(report).join('\n'), 'text/markdown')
}

export function exportFixPrompt(report: LiveReport) {
  if (report.fix_prompt) download(report.job_id + '-fix-prompt.md', report.fix_prompt, 'text/markdown')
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
