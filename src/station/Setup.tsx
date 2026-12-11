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
          <img alt="" src={'/art/floors/' + key + '-preview.png'} />
          <b>
            {item.name}
            {picked === key && <Check size={16} />}
          </b>
          <small>
            {key === 'old-garage'
              ? 'Vintage coupe · service workshop'
              : 'Open-wheel car · race garage'}
          </small>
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
const titles = [
  'Your personal QA crew.',
  'Name your workshop',
  'Choose your playground',
  'Meet your Crew Chief',
  'Recruit your mechanics',
  'Check your workstation',
]
export function Setup({ profile: p, update, finish }: Props) {
  const [ok, ready] = useState(false)
  const step = p.step
  const next = () => update({ step: step + 1 })
  const heading = titles[step]
  return (
    <div className={'setup-screen ' + (!step ? 'intro' : '')}>
      <header className="station-top">
        <span className="brand">
          <Flag /> PITSTOP QA
        </span>
        <span>Workshop setup</span>
      </header>
      <div className="setup-layout">
        <aside className="setup-side">
          <div className="setup-scene">
            <img src="/art/car.png" alt="Teal touring coupe" />
            <span>Motor works</span>
          </div>
          <ol>
            {steps.map((label, i) => (
              <li key={label} className={step === i ? 'current' : ''}>
                <span>{i < step ? <Check size={12} /> : String(i + 1).padStart(2, '0')}</span>
                {label}
              </li>
            ))}
          </ol>
        </aside>
        <main className="setup-main">
          <div className="setup-content">
            <div className="technical">
              {step
                ? 'WORKSHOP SETUP  /  ' + String(step).padStart(2, '0')
                : 'PITSTOP QA  /  FIRST LAUNCH'}
            </div>
            <h1>{heading}</h1>
            {step === 0 && (
              <>
                <p>
                  Bring a website into the bay, give the mechanics a test plan, and inspect the
                  evidence behind each result.
                </p>
                <div className="welcome-choices">
                  <button onClick={() => update({ intent: 'sample', step: 1 })}>
                    <Gauge />
                    <span>
                      <strong>Try sample</strong>
                      <small>Explore a recorded storefront inspection.</small>
                    </span>
                    <ArrowRight />
                  </button>
                  <button onClick={() => update({ intent: 'project', step: 1 })}>
                    <Wrench />
                    <span>
                      <strong>Bring my project</strong>
                      <small>Prepare a website running on this computer.</small>
                    </span>
                    <ArrowRight />
                  </button>
                </div>
                <p className="muted">Inspections run locally. Hosted planning is optional.</p>
              </>
            )}
            {step === 1 && (
              <>
                <label>
                  Workshop name
                  <input
                    value={p.name}
                    maxLength={70}
                    onChange={(e) => update({ name: e.target.value })}
                  />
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
                    <small>Stores the location only. No repository access is granted.</small>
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
                <p>Workshop preferences and project records stay on this device.</p>
              </>
            )}
            {step === 2 && (
              <>
                <p>Both bays run the same inspections. You can switch while viewing a ticket.</p>
                <BayPicker />
              </>
            )}
            {step === 3 && (
              <>
                <div className="chief-card">
                  <img src={portrait('foreman')} alt="Crew Chief" />
                  <div>
                    <strong>Service lead</strong>
                    <p>Coordinates the approved checks and assembles the report.</p>
                  </div>
                </div>
                <label>
                  Chief display name
                  <input
                    value={p.chief}
                    onChange={(e) => update({ chief: e.target.value })}
                    maxLength={40}
                  />
                </label>
                <div className="paper-note">
                  <strong>Deterministic planning</strong>
                  <p>
                    No key required. At local intake you can opt into a configured OpenAI model.
                    Only check IDs and aggregate control counts are sent.
                  </p>
                </div>
                <ProviderSettings />
              </>
            )}
            {step === 4 && (
              <>
                <p>
                  Select the default crew for future tickets. Scout needs a declared navigation
                  journey.
                </p>
                <CrewPicker roles={p.roles} change={(roles) => update({ roles })} />
              </>
            )}
            {step === 5 && (
              <>
                <p>
                  Check the resources used by this workspace. Each live job will ask for separate
                  authorization.
                </p>
                <Diagnostics onReady={ready} />
              </>
            )}
            {step > 0 && (
              <div className="setup-actions">
                <button className="secondary" onClick={() => update({ step: step - 1 })}>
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
              </div>
            )}
          </div>
        </main>
      </div>
    </div>
  )
}
