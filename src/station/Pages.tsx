import { useState } from 'react'
import {
  ArrowRight,
  BookOpen,
  Check,
  ChevronRight,
  FileCheck2,
  Flag,
  FolderOpen,
  LifeBuoy,
  ListChecks,
  Plus,
  Search,
  Settings2,
  Users,
  Warehouse,
  Wrench,
} from 'lucide-react'
import { checks, crew, specialists, type Check as Finding, type Job } from '../inspection/model'
import type { RecordEntry } from '../inspection/store'
import { inspect } from '../ui/context'
import { Summary } from '../ui/Details'
import { Dialog } from '../ui/Dialog'
import { BayPicker, CrewPicker, Diagnostics, ProviderSettings } from './Setup'
import { duties, localTarget, type Profile, type Project } from './profile'
import { portrait } from '../ui/art'

export const pages = [
  ['garage', 'Workshop', Warehouse],
  ['projects', 'Projects', FolderOpen],
  ['history', 'Runs', Flag],
  ['findings', 'Findings', Search],
  ['plans', 'Test plans', ListChecks],
  ['reports', 'Reports', FileCheck2],
  ['crew', 'Crew', Users],
  ['capabilities', 'Capabilities', Wrench],
  ['settings', 'Settings', Settings2],
  ['help', 'Help', LifeBuoy],
] as const
export type Page = (typeof pages)[number][0]
export const primaryPages: Page[] = ['garage', 'projects', 'history', 'findings', 'plans', 'reports', 'capabilities']
export const footPages: Page[] = ['crew', 'settings', 'help']
type Props = {
  page: Page
  profile: Profile
  update: (p: Partial<Profile>) => void
  records: RecordEntry[]
  record: RecordEntry
  intake: (project?: Project) => void
  open: (r: RecordEntry) => void
  finding: (f: Finding) => void
  draft: (j?: Job) => void
  setup: () => void
  tour: () => void
}
export function Nav({
  page,
  go,
  only = primaryPages,
  label = 'Workshop navigation',
}: {
  page: Page
  go: (p: Page) => void
  only?: Page[]
  label?: string
}) {
  return (
    <nav className="station-nav" aria-label={label}>
      {pages.filter(([id]) => only.includes(id)).map(([id, label, Icon]) => (
        <button
          key={id}
          title={label}
          aria-label={id === 'history' ? 'Job history' : label}
          aria-current={page === id ? 'page' : undefined}
          onClick={() => go(id)}
        >
          <Icon size={17} />
          <span>{label}</span>
        </button>
      ))}
    </nav>
  )
}
function Heading({
  title,
  hint,
  children,
}: {
  title: string
  hint: string
  children?: React.ReactNode
}) {
  return (
    <header className="catalog-head">
      <div>
        <h1>{title}</h1>
        <p>{hint}</p>
      </div>
      {children}
    </header>
  )
}
const blank: Project = { id: '', name: '', url: 'http://localhost:', goal: '', journey: '' }
function Projects({ profile, update, intake }: Pick<Props, 'profile' | 'update' | 'intake'>) {
  const [query, search] = useState('')
  const [edit, setEdit] = useState<Project | null>(null)
  const [error, setError] = useState('')
  const draftKey = 'pitstop.project-draft'
  function change(p: Project) {
    setEdit(p)
    localStorage.setItem(draftKey, JSON.stringify(p))
  }
  function start(p?: Project) {
    let draft: Project | null = null
    try {
      draft = JSON.parse(localStorage.getItem(draftKey) || 'null')
    } catch {
      /* Ignore an unreadable draft. */
    }
    setEdit(draft && draft.id === (p?.id ?? '') ? draft : (p ?? { ...blank }))
    setError('')
  }
  const rows = profile.projects.filter((p) =>
    (p.name + ' ' + p.url).toLowerCase().includes(query.toLowerCase()),
  )
  return (
    <>
      <Heading title="Projects" hint="Local websites and their declared inspection goals.">
        <button className="primary" onClick={() => start()}>
          <Plus size={16} />
          Add project
        </button>
      </Heading>
      <label className="searchbar">
        <Search size={16} />
        <input
          aria-label="Search projects"
          placeholder="Search projects"
          value={query}
          onChange={(e) => search(e.target.value)}
        />
      </label>
      {!rows.length && (
        <div className="paper empty-project">
          <img src="/art/car.png" alt="" />
          <h2>{query ? 'No matching projects' : 'Bring your first car into the bay'}</h2>
          <p>
            {query
              ? 'Try another name or local address.'
              : 'Save a running local website, then approve its checks at service intake.'}
          </p>
        </div>
      )}
      {rows.map((p) => (
        <article className="paper record-line" key={p.id}>
          <FolderOpen />
          <div>
            <h3>{p.name}</h3>
            <code>{p.url}</code>
            <p>{p.goal}</p>
          </div>
          <button className="secondary" onClick={() => start(p)}>
            Edit
          </button>
          <button
            className="primary"
            onClick={() => {
              update({ selected: p.id })
              intake(p)
            }}
          >
            Service intake
          </button>
        </article>
      ))}
      {edit && (
        <Dialog title={edit.id ? 'Edit project' : 'Add project'} close={() => setEdit(null)}>
          <form
            className="job-form"
            onSubmit={(e) => {
              e.preventDefault()
              const url = localTarget(edit.url)
              if (!url || !edit.name.trim() || !edit.goal.trim()) {
                setError(
                  'Enter a name, goal and HTTP loopback address without credentials, query or fragment.',
                )
                return
              }
              const saved = {
                ...edit,
                name: edit.name.trim(),
                url,
                id: edit.id || crypto.randomUUID(),
              }
              update({
                projects: [...profile.projects.filter((p) => p.id !== saved.id), saved],
                selected: saved.id,
              })
              localStorage.removeItem(draftKey)
              setEdit(null)
            }}
          >
            {(['name', 'url', 'goal', 'journey'] as const).map((field, i) => (
              <label key={field}>
                {
                  [
                    'Project name',
                    'Local website address',
                    'Expected behavior',
                    'Critical journey · optional',
                  ][i]
                }
                <input
                  required={field !== 'journey'}
                  maxLength={field === 'url' ? 500 : 160}
                  value={edit[field]}
                  onChange={(e) => change({ ...edit, [field]: e.target.value })}
                />
              </label>
            ))}
            <p>Saving a project grants no authority to inspect it.</p>
            {error && <p role="alert">{error}</p>}
            <button className="primary">Save project</button>
          </form>
        </Dialog>
      )}
    </>
  )
}
export function StationPages(props: Props) {
  const { page, profile, update, record, records, open, finding, draft } = props
  const [query, search] = useState('')
  const [severity, filter] = useState('All severities')
  const [which, select] = useState(record.job.id)
  const current = records.find((r) => r.job.id === which) ?? record
  const view = inspect(current)
  if (page === 'projects') return <Projects {...props} />
  if (page === 'crew')
    return (
      <>
        <Heading
          title="Inspection crew"
          hint="Recruit mechanics for future service tickets. Active assignments keep their original owners."
        />
        <div className="chief-card">
          <img src={portrait('foreman')} alt="" />
          <div>
            <h2>{profile.chief}</h2>
            <p>Required · service lead and plan coordination</p>
          </div>
        </div>
        <CrewPicker roles={profile.roles} change={(roles) => update({ roles })} />
        {!profile.roles.length && (
          <p role="status">Recruit a mechanic before starting another ticket.</p>
        )}
        <h3>Planned mechanics</h3>
        <p>Turbo · Inspector · Circuit · Shield · Replay</p>
      </>
    )
  if (page === 'capabilities')
    return (
      <>
        <Heading
          title="Capabilities"
          hint="Tools installed with the local runner and inputs each mechanic needs."
        />
        <div className="cap-grid">
          {specialists.map((id) => (
            <article className="paper capability" key={id}>
              <img src={portrait(id)} alt="" />
              <small>{crew[id].name}</small>
              <h2>{crew[id].role}</h2>
              <code>{duties[id].tool}</code>
              <p>{duties[id].checks}</p>
              <h4>Required inputs</h4>
              <p>{duties[id].needs}</p>
              <button
                className="secondary"
                onClick={() => {
                  update({ roles: [id] })
                  props.intake()
                }}
              >
                Prepare inspection <ArrowRight size={14} />
              </button>
            </article>
          ))}
        </div>
      </>
    )
  if (page === 'settings')
    return (
      <>
        <Heading title="Workshop settings" hint="Preferences apply to this device." />
        <section className="paper preferences">
          <label>
            Workshop name
            <input
              value={profile.name}
              maxLength={70}
              onChange={(e) => update({ name: e.target.value })}
            />
          </label>
          <label>
            Chief display name
            <input
              value={profile.chief}
              maxLength={40}
              onChange={(e) => update({ chief: e.target.value })}
            />
          </label>
          <label className="checkrow">
            <input
              type="checkbox"
              checked={profile.quiet}
              onChange={(e) => update({ quiet: e.target.checked })}
            />
            Low-resource floor · limit refresh and reduce movement
          </label>
          <h2>Playground</h2>
          <BayPicker />
          <ProviderSettings />
          <h2>Device diagnostics</h2>
          <Diagnostics />
        </section>
      </>
    )
  if (page === 'help')
    return (
      <>
        <Heading
          title="Workshop handbook"
          hint="From local website to a reproducible service report."
        />
        <div className="paper handbook">
          {[
            'Start your website and save its loopback address under Projects.',
            'In Service intake, connect the local runner and review the expected results.',
            'Authorize the ticket. Select a mechanic or a finding to inspect its evidence.',
            'Export the report. Approve a new inspection after repairing the website.',
          ].map((s, i) => (
            <p key={s}>
              <b>{i + 1}</b>
              {s}
            </p>
          ))}
          <button className="primary" onClick={props.tour}>
            <BookOpen size={15} />
            Tour the workshop
          </button>{' '}
          <button className="secondary" onClick={props.setup}>
            Revisit setup
          </button>
        </div>
      </>
    )
  if (page === 'history')
    return (
      <>
        <Heading title="Run history" hint="Recorded sample tickets saved on this device." />
        <div className="paper">
          {records.map((r) => (
            <button className="record-line" key={r.job.id} onClick={() => open(r)}>
              <Flag />
              <span>
                <strong>{r.job.name}</strong>
                <small>
                  {r.job.id} · {new Date(r.job.created).toLocaleString()}
                </small>
              </span>
              <b>{inspect(r).status}</b>
              <ChevronRight size={16} />
            </button>
          ))}
        </div>
      </>
    )
  const ticket = (
    <label className="ticket-select">
      Sample ticket
      <select value={current.job.id} onChange={(e) => select(e.target.value)}>
        {records.map((r) => (
          <option key={r.job.id} value={r.job.id}>
            {r.job.id} · {r.job.name}
          </option>
        ))}
      </select>
    </label>
  )
  if (page === 'reports')
    return (
      <>
        <Heading
          title="Service reports"
          hint="Inspection sheet for the selected recorded ticket."
        />
        {ticket}
        <article className="paper service-sheet">
          <Summary record={current} view={view} onRun={() => draft(current.job)} />
        </article>
      </>
    )
  if (page === 'plans')
    return (
      <>
        <Heading
          title="Test plans"
          hint="Expectations and assigned mechanics preserved with each sample ticket."
        />
        {ticket}
        <article className="paper">
          <div className="record-line">
            <ListChecks />
            <div>
              <h2>{current.job.name}</h2>
              <p>{current.job.goals}</p>
            </div>
            <button className="secondary" onClick={() => draft(current.job)}>
              Use as new draft
            </button>
          </div>
          {checks
            .filter((c) => current.job.roles.includes(c.owner))
            .map((c) => (
              <div className="record-line" key={c.id}>
                <img src={portrait(c.owner)} alt="" />
                <div>
                  <strong>{c.title}</strong>
                  <small>
                    {crew[c.owner].name} · {c.expected}
                  </small>
                </div>
              </div>
            ))}
        </article>
      </>
    )
  const found = view.findings.filter(
    (f) =>
      (severity === 'All severities' || f.severity === severity) &&
      (f.issue + ' ' + f.path).toLowerCase().includes(query.toLowerCase()),
  )
  return (
    <>
      <Heading
        title="Findings register"
        hint="Observations belong to the selected ticket and its inspection time."
      />
      {ticket}
      <div className="filter-line">
        <label className="searchbar">
          <Search size={16} />
          <input
            aria-label="Search findings"
            value={query}
            placeholder="Search title or path"
            onChange={(e) => search(e.target.value)}
          />
        </label>
        <select aria-label="Severity" value={severity} onChange={(e) => filter(e.target.value)}>
          {['All severities', 'High', 'Medium', 'Low'].map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
      </div>
      <div className="paper">
        {found.map((f) => (
          <button className="record-line" key={f.id} onClick={() => finding(f)}>
            <span className={'severity ' + f.severity?.toLowerCase()}>{f.severity}</span>
            <div>
              <strong>{f.issue}</strong>
              <small>
                {f.path} · {crew[f.owner].name} · sample evidence
              </small>
            </div>
            <ChevronRight />
          </button>
        ))}
        {!found.length && (
          <p className="record-line">
            <Check size={16} />
            No matching findings in this ticket.
          </p>
        )}
      </div>
    </>
  )
}
