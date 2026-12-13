import { useEffect, useState } from 'react'
import {
  ArrowLeft,
  ArrowRight,
  Check,
  Flag,
  FolderOpen,
  Gauge,
  RotateCcw,
  Wrench,
} from 'lucide-react'
import { crew, specialists, type Specialist } from '../inspection/model'
import { playgrounds, type Playground } from '../garage/floorMap'
import {
  desktop,
  duties,
  readiness,
  selectTheme,
  theme,
  type Profile,
  type Readiness,
} from './profile'
import { portrait } from '../ui/art'

export function ProviderSettings() {
  const [model, setModel] = useState('')
  const [key, setKey] = useState('')
  const [budget, setBudget] = useState(512)
  const [status, message] = useState('')
  const [busy, working] = useState(false)
  if (!desktop) return null
  async function configure(test: boolean) {
    working(true)
    try {
      if (test) message(await desktop!.testProvider({ key, model, budget }))
      else {
        await desktop!.saveProvider({ key, model, budget })
        setKey('')
        message('Configuration saved on this device. Enable hosted planning per connection.')
      }
    } catch {
      message('Check the model ID, API key, token limit and Windows credential storage.')
    } finally {
      working(false)
    }
  }
  return (
    <details className="provider-config">
      <summary>Configure optional OpenAI planner</summary>
      <p>
        Check model access contacts OpenAI. Save configuration encrypts the key using Windows
        credential storage. Each job connection requires opt-in.
      </p>
      <label>
        OpenAI model ID
        <input
          value={model}
          placeholder="Use configured model"
          onChange={(e) => setModel(e.target.value)}
        />
      </label>
      <label>
        API key
        <input
          type="password"
          autoComplete="off"
          value={key}
          placeholder="Use saved or configured key"
          onChange={(e) => setKey(e.target.value)}
        />
      </label>
      <label>
        Maximum output tokens
        <input
          type="number"
          min="64"
          max="512"
          value={budget}
          onChange={(e) => setBudget(Number(e.target.value))}
        />
      </label>
      <div className="action-row">
        <button className="secondary" disabled={busy} onClick={() => void configure(true)}>
          Check model access
        </button>
        <button className="secondary" disabled={busy} onClick={() => void configure(false)}>
          Save configuration
        </button>
      </div>
      <p role="status">{status}</p>
    </details>
  )
}
export function BayPicker() {
  const [picked, setPicked] = useState(theme)
  return (
    <div className="bay-options">
      {Object.entries(playgrounds).map(([key, item]) => (
        <button
          key={key}
          aria-pressed={picked === key}
          onClick={() => {
            selectTheme(key as Playground)
            setPicked(key as Playground)
          }}
        >
          <img alt="" src={item.preview} />
          <b>
            {item.name}
            {picked === key && (
              <span className="picked">
                <Check size={13} strokeWidth={3} />
                Picked
              </span>
            )}
          </b>
          <small>{item.blurb}</small>
        </button>
      ))}
    </div>
  )
}
export function CrewPicker({
  roles,
  change,
}: {
  roles: Specialist[]
  change: (roles: Specialist[]) => void
}) {
  return (
    <div className="mechanics">
      {specialists.map((id) => (
        <label key={id} className={roles.includes(id) ? 'recruited' : ''}>
          <span className={'mechanic-picture ' + id}>
            <img src={portrait(id)} alt="" />
          </span>
          <span>
            <strong>{crew[id].name}</strong>
            <small>{crew[id].role}</small>
          </span>
          <input
            aria-label={'Recruit ' + crew[id].name}
            type="checkbox"
            checked={roles.includes(id)}
            onChange={(e) =>
              change(e.target.checked ? [...roles, id] : roles.filter((r) => r !== id))
            }
          />
          <p>{duties[id].checks}</p>
        </label>
      ))}
    </div>
  )
}
export function Diagnostics({ onReady }: { onReady?: (ok: boolean) => void }) {
  const [rows, setRows] = useState<Readiness[]>([])
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    let active = true
    readiness()
      .catch(() => [
        {
          name: 'Desktop runtime',
          ok: false,
          detail: 'Diagnostics could not reach the desktop process.',
        },
      ])
      .then((result) => {
        if (active) {
          setRows(result)
          onReady?.(result.every((x) => x.ok))
        }
      })
    return () => {
      active = false
    }
  }, [attempt, onReady])
  return (
    <div>
      <div className="diagnostics" role="status">
        {rows.length
          ? rows.map((r) => (
              <div key={r.name}>
                <span className={r.ok ? 'positive' : 'bad'}>{r.ok ? '✓' : '!'}</span>
                <span>
                  <strong>{r.name}</strong>
                  <small>{r.detail}</small>
                </span>
              </div>
            ))
          : 'Checking this device…'}
      </div>
      <button
        className="secondary"
        onClick={() => {
          onReady?.(false)
          setRows([])
          setAttempt(attempt + 1)
        }}
      >
        <RotateCcw size={14} />
        Retry checks
      </button>
    </div>
  )
}
type Props = { profile: Profile; update: (p: Partial<Profile>) => void; finish: () => void }
const steps = ['Welcome', 'Workspace', 'Playground', 'Crew Chief', 'Mechanics', 'Readiness']
const titles: [string, string, string][] = [
  ['Your personal QA ', 'crew', '.'],
  ['Name your ', 'workshop', '.'],
  ['Pick a ', 'playground', '.'],
  ['Meet your ', 'Crew Chief', '.'],
  ['Recruit your ', 'mechanics', '.'],
  ['Check your ', 'workstation', '.'],
]
const leads = [
  'Bring a website into the bay, give the mechanics a test plan, and inspect the evidence behind every result.',
  'Workshop preferences and project records stay on this device.',
  'This is where your crew works while they test. Both bays run the same inspections, and you can switch any time.',
  'One supervisor runs the floor. Every check passes through the Chief, so it is the one worth setting up by hand.',
  'Choose the default crew for new tickets. Scout needs a declared navigation journey.',
  'Check the resources this workspace uses. Each live job still asks for its own authorization.',
]
const planned = [
  ['turbo', 'Turbo', 'Performance budgets'],
  ['inspector', 'Inspector', 'Accessibility audits'],
  ['circuit', 'Circuit', 'API and network checks'],
  ['replay', 'Replay', 'Session playback'],
] as const
export function Setup({ profile: p, update, finish }: Props) {
  const [ok, ready] = useState(false)
  const step = p.step
  const next = () => update({ step: step + 1 })
  const [before, mark, after] = titles[step]
  return (
    <div className="setup-screen">
      <div className="setup-backdrop" aria-hidden="true">
        <img src={playgrounds[theme()].preview} alt="" />
      </div>
      <main className="setup-card" aria-labelledby="setup-title">
        <header className="setup-card-top">
          <span className="brand">
            <span className="brand-mark" aria-hidden="true">
              <Flag size={15} strokeWidth={2.4} />
            </span>
            PitStop <span>QA</span>
          </span>
          <span className="setup-step">
            {steps[step]} · {step + 1} of {steps.length}
          </span>
        </header>
        <ol className="setup-progress" aria-label={'Setup step ' + (step + 1) + ' of ' + steps.length}>
          {steps.map((label, i) => (
            <li key={label} className={i <= step ? 'done' : ''} aria-current={i === step ? 'step' : undefined}>
              <span className="sr-only">{label}</span>
            </li>
          ))}
        </ol>
        <h1 id="setup-title">
          {before}
          <mark>{mark}</mark>
          {after}
        </h1>
        <p className="setup-lead">{leads[step]}</p>
        <div className="setup-body">
          {step === 0 && (
            <>
              <div className="welcome-choices">
                <button onClick={() => update({ intent: 'sample', step: 1 })}>
                  <span className="choice-icon">
                    <Gauge size={18} />
                  </span>
                  <span>
                    <strong>Try sample</strong>
                    <small>Watch the crew inspect a recorded storefront with three planted defects.</small>
                    <em>No setup. Nothing leaves this device.</em>
                  </span>
                  <ArrowRight size={18} />
                </button>
                <button onClick={() => update({ intent: 'project', step: 1 })}>
                  <span className="choice-icon">
                    <Wrench size={18} />
                  </span>
                  <span>
                    <strong>Bring my project</strong>
                    <small>Inspect a website running on this computer, with checks you approve.</small>
                    <em>Needs the desktop runner and a localhost address.</em>
                  </span>
                  <ArrowRight size={18} />
                </button>
              </div>
              <p className="setup-foot-note">Inspections run locally. Hosted planning is optional and off by default.</p>
            </>
          )}
          {step === 1 && (
            <div className="setup-fields">
              <label>
                Workshop name
                <input value={p.name} maxLength={70} onChange={(e) => update({ name: e.target.value })} />
              </label>
              {desktop && (
                <label>
                  Project folder · optional
                  <button
                    className="secondary"
                    onClick={async () => {
                      const folder = await desktop?.folder()
                      if (folder) update({ folder })
                    }}
                  >
                    <FolderOpen size={16} />
                    {p.folder || 'Choose folder'}
                  </button>
                  <small>
                    Stores the location. Read-only code checks need your approval again at service intake.
                  </small>
                </label>
              )}
              <label>
                Inspection detail
                <select
                  value={p.detail}
                  onChange={(e) => update({ detail: e.target.value as Profile['detail'] })}
                >
                  <option value="developer">Developer · show technical identifiers</option>
                  <option value="simple">Simplified · emphasize outcomes</option>
                </select>
              </label>
            </div>
          )}
          {step === 2 && <BayPicker />}
          {step === 3 && (
            <div className="setup-fields">
              <div className="chief-card">
                <img src={portrait('foreman')} alt="Crew Chief" />
                <div>
                  <strong>
                    {p.chief || 'Crew Chief'} <em className="chip brand">chief</em>
                  </strong>
                  <p>Assigns approved checks, keeps the task board and files the service report.</p>
                </div>
              </div>
              <ul className="setup-duties">
                <li>Routes every check to the mechanic who owns it.</li>
                <li>Holds back any action that changes state until you approve it.</li>
                <li>Independently replays a failure before it becomes a finding.</li>
              </ul>
              <label>
                What should we call your Chief?
                <input value={p.chief} onChange={(e) => update({ chief: e.target.value })} maxLength={40} />
              </label>
              <div className="paper-note">
                <strong>Deterministic planning</strong>
                <p>
                  No key required. At local intake you can opt into a configured OpenAI model. Only check
                  IDs and aggregate control counts are sent.
                </p>
              </div>
              <ProviderSettings />
            </div>
          )}
          {step === 4 && (
            <>
              <CrewPicker roles={p.roles} change={(roles) => update({ roles })} />
              <div className="planned-crew" aria-label="Planned mechanics">
                <span>Joining later</span>
                {planned.map(([id, name, job]) => (
                  <span key={id} className="planned-chip" title={job}>
                    <img src={portrait(id)} alt="" />
                    {name}
                  </span>
                ))}
              </div>
            </>
          )}
          {step === 5 && <Diagnostics onReady={ready} />}
        </div>
        {step > 0 && (
          <footer className="setup-actions">
            <button className="ghost" onClick={() => update({ step: step - 1 })}>
              <ArrowLeft size={15} />
              Back
            </button>
            <button
              className="primary"
              disabled={
                (step === 1 && !p.name.trim()) ||
                (step === 3 && !p.chief.trim()) ||
                (step === 4 && !p.roles.length) ||
                (step === 5 && !ok)
              }
              onClick={step === 5 ? finish : next}
            >
              {step === 5 ? 'Open workshop' : 'Continue'}
              <ArrowRight size={15} />
            </button>
          </footer>
        )}
      </main>
    </div>
  )
}
