import {
  checks,
  clock,
  crew,
  snapshot,
  timeline,
  verdict,
  type Job,
  type Role,
} from '../inspection/model'
import type { RecordEntry } from '../inspection/store'

export function inspect(r: RecordEntry) {
  const events = r.live?.events ?? timeline(r.job)
  const view = snapshot(events, r.elapsed)
  const total = r.live?.planned ?? checks.filter((c) => r.job.roles.includes(c.owner)).length
  const terminal = r.live ? r.live.status !== 'running' : view.completed || r.cancelled
  return {
    ...view,
    total,
    terminal,
    events,
    percent: Math.round((view.results.length / total) * 100),
    verdict: r.live?.verdict ?? verdict(r.job, r.elapsed, r.cancelled),
    status: r.cancelled
      ? 'Cancelled'
      : r.live?.status === 'failed'
        ? 'Interrupted'
        : view.completed
          ? 'Completed'
          : 'In service',
  }
}
export type View = ReturnType<typeof inspect>
export function workerTask(role: Role, view: View, job: Job) {
  if (view.status === 'Cancelled') return 'Inspection cancelled'
  if (view.status === 'Interrupted') return 'Inspection interrupted'
  if (role === 'foreman') return view.completed ? 'Service report filed' : crew.foreman.task
  if (!job.roles.includes(role)) return 'Off duty'
  const phase = [...view.observed]
    .reverse()
    .find((e) => e.type.startsWith('agent.') && 'role' in e && e.role === role)
  if (phase?.type === 'agent.completed') return 'Back at station'
  if (phase?.type === 'agent.working')
    return job.fixture === 'local' ? phase.message : crew[role].task
  return phase ? 'Walking to the bay' : 'Awaiting assignment'
}
export function reportMarkdown(r: RecordEntry, v: View) {
  const lines = [
    '# ' + r.job.name + ' — simulated service report',
    '',
    r.job.id + ' · ' + r.job.url,
    'Fixture: ' + r.job.fixture,
    'Goal: ' + r.job.goals,
    'Verdict: ' + v.verdict,
    '',
    v.results.length +
      ' / ' +
      v.total +
      ' checks executed. ' +
      v.passed +
      ' passed, ' +
      (v.results.length - v.passed) +
      ' failed, ' +
      (v.total - v.results.length) +
      ' unexecuted.',
    '',
    'All findings and evidence are simulated examples.',
    '',
    '## Check results',
    ...v.results.map(
      (e) =>
        '- ' +
        (e.passed ? 'PASS' : 'FAIL') +
        ' · ' +
        e.check.title +
        ' · ' +
        crew[e.check.owner].name,
    ),
    '',
    '## Findings',
  ]
  for (const c of v.findings)
    lines.push(
      '',
      '### ' + c.issue,
      c.severity + ' · ' + c.path,
      'Expected: ' + c.expected,
      'Observed: ' + c.actual,
      'Steps:',
      ...c.steps.map((s, i) => i + 1 + '. ' + s),
    )
  lines.push('', '## Activity', ...v.observed.map((e) => '- ' + clock(e.at) + ' ' + e.message))
  return lines.join('\n')
}
