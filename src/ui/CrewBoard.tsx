import { checks, crew, specialists, type Check, type Specialist } from '../inspection/model'
import type { RecordEntry } from '../inspection/store'
import type { View } from './context'
import { portrait } from './art'

type Props = {
  record: RecordEntry
  view: View
  openEvidence: (check: Check) => void
  inspectCrew: (role: Specialist) => void
}

export function CrewBoard({ record, view, inspectCrew, openEvidence }: Props) {
  const assignments = record.live ? record.live.assignments : checks.filter(check => record.job.roles.includes(check.owner))
  const results = new Map(view.results.map(event => [event.check.id, event]))

  const findings = new Map(view.findings.map(check => [check.id, check]))
  return (
    <section className="crew-board" aria-label="Inspection assignments">
      {specialists.filter(role => record.job.roles.includes(role)).map(role => {
        const tasks = assignments.filter(check => check.owner === role)
        return (
          <section key={role} className={'task-lane ' + role} aria-label={crew[role].name + ' assignments'}>
            <button className="lane-heading" onClick={() => inspectCrew(role)}>
              <img src={portrait(role)} alt="" />
              <span><strong>{crew[role].name}</strong><small>{crew[role].role}</small></span>
            </button>
            <p className="lane-count">{tasks.filter(task => results.has(task.id)).length} of {tasks.length} recorded</p>
            {tasks.map(task => {
              const result = results.get(task.id)
              const finding = findings.get(task.id)
              const state = result ? result.check.result ?? (result.passed ? 'passed' : 'failed') : view.terminal ? 'untested' : 'planned'
              return (
                <details className="task-slip" key={task.id}>
                  <summary><span className={'task-state ' + state}>{state}</span><strong>{task.title}</strong></summary>
                  <p><b>Expected</b> {task.expected}</p>
                  {result && <p><b>Observed</b> {result.check.actual}</p>}
                  {finding && <button className="secondary" onClick={() => openEvidence(finding)}>Open evidence</button>}
                </details>
              )
            })}
          </section>
        )
      })}
    </section>
  )
}
