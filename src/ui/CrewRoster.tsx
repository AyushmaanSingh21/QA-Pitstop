import { crew, type Role } from '../inspection/model'
import type { RecordEntry } from '../inspection/store'
import { portrait } from './art'
import { crewLoad, presence, workerTask, type View } from './context'

const order: Role[] = ['foreman', 'wrench', 'polish', 'scout', 'locksmith']

/** Sidebar crew list: who is on the floor, what they are doing, how far along. */
export function CrewRoster({ record, view, chief, open }: { record: RecordEntry; view: View; chief: string; open: (role: Role) => void }) {
  return (
    <ul className="rail-roster">
      {order.map((role) => {
        const state = presence(role, view, record.job)
        const { done, total } = crewLoad(role, record, view)
        const name = role === 'foreman' ? chief : crew[role].name
        return (
          <li key={role}>
            <button aria-label={name + ', ' + state + ': ' + workerTask(role, view, record.job)} onClick={() => open(role)}>
              <img src={portrait(role)} alt="" />
              <span className="roster-copy">
                <span className="roster-name">
                  <b>{name}</b>
                  {role === 'foreman' && <em className="chip brand">chief</em>}
                </span>
                <small className="roster-role">
                  {role === 'foreman' ? 'Service lead' : crew[role].role}
                  <span className={'presence ' + state}>
                    <i />
                    {state}
                  </span>
                </small>
                <span className="roster-meter" aria-hidden="true">
                  <i style={{ width: total ? (done / total) * 100 + '%' : 0 }} />
                </span>
              </span>
            </button>
          </li>
        )
      })}
    </ul>
  )
}
