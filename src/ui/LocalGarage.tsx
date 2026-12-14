import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react'
import { ArrowRight, Flag, History, Play, Warehouse } from 'lucide-react'
import { desktop, selectTheme } from '../station/profile'
import { LocalFindings } from '../station/LocalFindings'
import { CrewPicker } from '../station/Setup'
import { portrait } from './art'
import { crew, specialists, type Specialist, type Check, type Role } from '../inspection/model'
import {
  liveRecord,
  localClient,
  oracleSummary,
  tiers,
  type Config,
  type JobSnapshot,
  type Row,
  type Suite,
} from '../inspection/local'
import { ReportPage } from './Report'
import { EmptyState } from './EmptyState'
import { Workspace } from './Workspace'
import { Evidence, WorkerDetails } from './Details'
import { Dialog } from './Dialog'
import { inspect } from './context'

const windowDesktopDefaults = () => desktop?.defaults()

type Detail = Role | 'cancel' | Check | null
function message(e: unknown) {
  return e instanceof Error ? e.message : 'The local runner could not complete the request.'
}

export default function LocalGarage() {
  const [token, setToken] = useState('')
  const [config, setConfig] = useState<Config>()
  const [rows, setRows] = useState<Row[]>([])
  const [active, setActive] = useState('')
  const [snap, setSnap] = useState<JobSnapshot>()
  const [detail, setDetail] = useState<Detail>(null)
  const [error, setError] = useState('')
  const [elapsed, setElapsed] = useState(0)
  const [busy, setBusy] = useState(false)
  const [addAction, setAddAction] = useState(false)
  const [addJourney, setAddJourney] = useState(false)
  const [addOracle, setAddOracle] = useState(false)
  const [roles, setRoles] = useState<Specialist[]>(specialists)
  const [service, setService] = useState<'custom' | 'quick' | 'full' | 'retest'>('custom')
  const [connection, setConnection] = useState('')
  const [register, setRegister] = useState<'intake' | 'runs' | 'findings' | 'plans' | 'reports'>(
    'intake',
  )
  const [filter, setFilter] = useState('')
  const [form, setForm] = useState(true)
  const [full, setFull] = useState<boolean>()
  const [agentsChoice, setAgentsChoice] = useState<boolean>()
  const [tier, setTier] = useState<number>()
  const [rerunSuite, setRerunSuite] = useState<Suite>()
  const [draft, setDraft] = useState({ key: '', url: '' })
  const [reportPage, setReportPage] = useState(false)
  const template = rerunSuite ?? config?.suite
  const agents = !!config?.crew && service !== 'quick' && (agentsChoice ?? !!template?.agents)
  const fullCheckup =
    agents || (service !== 'quick' && (full ?? (template?.catalogue === 'full' || !!config?.crew)))
  const chosenTier = tier ?? template?.tier ?? 1
  const client = useMemo(() => localClient(token), [token])
  const loadEvidence = useCallback(
    (name: string) => client.evidence(active, name),
    [client, active],
  )
  const history = useCallback(async () => setRows(await client.json<Row[]>('jobs')), [client])
  useEffect(() => {
    const desktop = (window as Window & { pitstopDesktop?: { token: () => Promise<string> } })
      .pitstopDesktop
    if (!desktop) return
    let active = true
    void desktop
      .token()
      .then(async (secret) => {
        const settings = await localClient(secret).json<Config>('config')
        const defaults = await windowDesktopDefaults()
        if (active) {
          if (defaults) {
            selectTheme(defaults.theme)
            localStorage.setItem('pitstop.low-resource', String(defaults.quiet))
            if (defaults.project && defaults.project.url === settings.suite.url) {
              settings.suite = {
                ...settings.suite,
                name: defaults.project.name,
                goal: defaults.project.goal,
              }
            }
          }
          setRoles(defaults?.roles ?? settings.suite.mechanics ?? specialists)
          setToken(secret)
          setConfig(settings)
        }
      })
      .catch(() => {
        if (active) setError('Desktop pairing failed. Reopen the garage or enter a runner token.')
      })
    return () => {
      active = false
    }
  }, [])

  async function pair(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const secret = String(new FormData(event.currentTarget).get('token') ?? '').trim()
    try {
      const c = await localClient(secret).json<Config>('config')
      setToken(secret)
      setConfig(c)
      setError('')
    } catch (e) {
      setError(message(e))
    }
  }
  useEffect(() => {
    if (config) void history().catch((e) => setError(message(e)))
  }, [config, history])
  useEffect(() => {
    if (!active) return
    let disposed = false,
      stop: (() => void) | undefined,
      retry: number | undefined
    let lastSeq = 0
    function reconnect() {
      if (!disposed) {
        setConnection('Reconnecting after event ' + lastSeq)
        window.clearTimeout(retry)
        retry = window.setTimeout(connect, 500)
      }
    }
    async function connect() {
      stop?.()
      try {
        const snapshot = await client.json<JobSnapshot>('jobs/' + active)
        if (disposed) return
        setConnection('')
        lastSeq = snapshot.seq
        setSnap(snapshot)
        setError('')
        if (snapshot.status !== 'running') {
          void history().catch((e) => setError(message(e)))
          return
        }
        stop = client.subscribe(
          active,
          lastSeq,
          (event) => {
            if (disposed || event.job_id !== active || event.seq <= lastSeq) return
            if (event.seq !== lastSeq + 1) {
              stop?.()
              reconnect()
              return
            }
            lastSeq = event.seq
            setSnap((prev) =>
              prev?.id === active
                ? { ...prev, seq: event.seq, events: [...prev.events, event] }
                : prev,
            )
          },
          reconnect,
        )
      } catch (e) {
        if (!disposed) {
          setError(message(e))
          reconnect()
        }
      }
    }
    void connect()
    return () => {
      disposed = true
      stop?.()
      window.clearTimeout(retry)
    }
  }, [active, client, history])

  useEffect(() => {
    if (!snap) return
    const last = snap.events.at(-1)?.at ?? 0
    function tick() {
      setElapsed(
        Math.max(
          last,
          Math.min(
            Date.now() / 1000 - snap!.started,
            snap!.status === 'running' ? Infinity : last + 3,
          ),
        ),
      )
    }
    tick()
    const timer = window.setInterval(tick, 200)
    return () => window.clearInterval(timer)
  }, [snap])

  function open(id: string, selected: Detail | 'report' = null) {
    setActive(id)
    setForm(false)
    setReportPage(selected === 'report')
    setDetail(selected === 'report' ? null : selected)
    setError('')
  }
  async function start(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!template || busy) return
    const data = new FormData(event.currentTarget)
    const suite: Suite = {
      ...template,
      mechanics: roles,
      url: String(data.get('url')),
      name: String(data.get('name')),
      goal: String(data.get('goal')),
      screenshots: data.has('screenshots'),
      action: !roles.includes('wrench')
        ? null
        : data.has('buttonName')
          ? { button: String(data.get('buttonName')), heading: String(data.get('actionHeading')) }
          : template.action,
      replay_state: data.has('buttonName')
        ? data.has('stateless')
          ? 'stateless_fixture'
          : 'unknown'
        : template.replay_state,
      oracles: roles.includes('wrench') ? template.oracles : [],
      journeys: !roles.includes('scout')
        ? []
        : data.has('journeyLink')
          ? [
              ...template.journeys,
              {
                persona: String(data.get('journeyPersona')),
                link: String(data.get('journeyLink')),
                path: String(data.get('journeyPath')),
                heading: String(data.get('journeyHeading')),
              },
            ]
          : template.journeys,
      product_oracle: data.has('requirement')
        ? {
            version: 1,
            requirement: String(data.get('requirement')),
            unit_price: String(data.get('unit_price')),
            quantity: String(data.get('quantity')),
            subtotal: String(data.get('subtotal')),
          }
        : null,
      catalogue: fullCheckup ? 'full' : 'basic',
      tier: chosenTier as Suite['tier'],
      use_project: fullCheckup && data.has('useProject'),
      agents: fullCheckup && agents,
      protected_paths: String(data.get('protected') ?? '')
        .split(/[\s,]+/)
        .filter((path) => path.startsWith('/'))
        .slice(0, 10),
      // A rerun replays the crew's earlier checks, unless the crew is exploring again and may re-propose them.
      proposed: agents ? [] : (template.proposed ?? []),
    }
    if (service === 'quick') {
      suite.action = null
      suite.oracles = []
      suite.journeys = []
      suite.product_oracle = null
      suite.replay_state = 'unknown'
    }
    if (!roles.length || (!fullCheckup && roles.length === 1 && roles[0] === 'scout' && !suite.journeys.length)) {
      setError('Choose a mechanic with a runnable check. Scout requires a declared journey.')
      return
    }
    setBusy(true)
    try {
      const row = await client.json<Row>('jobs', { suite, authorized: data.has('authorized') })
      open(row.id)
      await history()
    } catch (e) {
      setError(message(e))
    } finally {
      setBusy(false)
    }
  }
  async function cancel() {
    try {
      await client.json('jobs/' + active + '/cancel', {})
      setSnap(await client.json('jobs/' + active))
      setDetail(null)
    } catch (e) {
      setError(message(e))
    }
  }
  const record =
    snap?.id === active
      ? liveRecord(snap, Math.max(snap.events.at(-1)?.at ?? 0, elapsed))
      : undefined
  const view = record ? inspect(record) : undefined
  return (
    <div className="station local-station">
      <header className="station-top">
        <span className="brand">
          <span className="brand-mark" aria-hidden="true">
            <Flag size={15} strokeWidth={2.4} />
          </span>
          PitStop <span>QA</span>
        </span>
        <span className="version-chip">local runner</span>
        <span className="top-spacer" />
        <span className="sample-badge live">
          <Warehouse size={13} />
          Local Chromium
        </span>
          {config && (
            <button
              className="primary new-job"
              onClick={() => {
                setRegister('intake')
                setRerunSuite(undefined)
                setService('custom')
                setAgentsChoice(undefined)
                setFull(undefined)
                setTier(undefined)
                setAddOracle(false)
                setAddAction(false)
                setAddJourney(false)
                setForm(true)
                setError('')
                void history().catch((e) => setError(message(e)))
              }}
            >
              New inspection / history
            </button>
          )}
      </header>
      <div className="station-body">
        {config && (
          <aside className="station-rail">
            <nav className="station-nav" aria-label="Local navigation">
              {(['intake', 'runs', 'findings', 'plans', 'reports'] as const).map((key, i) => (
                <button
                  key={key}
                  aria-current={form && register === key ? 'page' : undefined}
                  onClick={() => {
                    setRegister(key)
                    setForm(true)
                    setDetail(null)
                    void history().catch((e) => setError(message(e)))
                  }}
                >
                  {['Service intake', 'Runs', 'Findings', 'Test plans', 'Reports'][i]}
                </button>
              ))}
              {active && (
                <button
                  aria-current={!form && !reportPage ? 'page' : undefined}
                  onClick={() => {
                    setForm(false)
                    setReportPage(false)
                    setDetail(null)
                  }}
                >
                  Workshop
                </button>
              )}
              {active && (
                <button
                  aria-current={!form && reportPage ? 'page' : undefined}
                  onClick={() => {
                    setForm(false)
                    setReportPage(true)
                    setDetail(null)
                  }}
                >
                  Report
                </button>
              )}
              {desktop && <button onClick={() => void desktop?.home()}>Workspace home</button>}
            </nav>
          </aside>
        )}
        <main className={'station-page ' + (!form && !reportPage ? 'floor-page' : '')}>
          <div className="page-title">
            <div>
              <h1>
                Service garage<span className="title-dot">.</span>
              </h1>
              <p>{config?.origin ?? 'Connect to the runner on this device.'}</p>
            </div>
          </div>
          {connection && !form && (
            <p className="notice" role="status">
              {connection}
            </p>
          )}
          {error && (
            <p className="notice" role="alert">
              {error}
            </p>
          )}
          {!config ? (
            <form className="panel job-form" onSubmit={pair}>
              <EmptyState art="disconnected" title="Runner not connected" compact>
                Paste the pairing token the runner printed on this device.
              </EmptyState>
              <label>
                Runner token
                <input type="password" name="token" required autoComplete="off" />
              </label>
              <button className="primary">Connect runner</button>
            </form>
          ) : form && register === 'findings' ? (
            <LocalFindings rows={rows} client={client} open={open} />
          ) : form && register !== 'intake' && register !== 'findings' ? (
            <section>
              <h2>
                {
                  { runs: 'Run history', plans: 'Approved test plans', reports: 'Service reports' }[
                    register
                  ]
                }
              </h2>
              <label className="searchbar">
                <input
                  aria-label="Filter local tickets"
                  placeholder="Search project or run ID"
                  value={filter}
                  onChange={(e) => setFilter(e.target.value)}
                />
              </label>
              <div className="paper">
                {rows
                  .filter((row) =>
                    (row.suite.name + row.id).toLowerCase().includes(filter.toLowerCase()),
                  )
                  .map((row) => (
                    <div key={row.id} className="record-line">
                      <div>
                        <strong>{row.suite.name}</strong>
                        <small>
                          {row.id} · {new Date(row.started * 1000).toLocaleString()} · {row.status}
                        </small>
                        {register === 'plans' && (
                          <details>
                            <summary>{row.plan.length} approved checks</summary>
                            {row.plan.map((c) => (
                              <p key={c.id}>
                                {crew[c.owner].name} · {c.expected}
                              </p>
                            ))}
                          </details>
                        )}
                      </div>
                      {register === 'plans' && (
                        <button
                          className="secondary"
                          onClick={() => {
                            setService('retest')
                            setRerunSuite(row.suite)
                            setRoles(row.suite.mechanics ?? specialists)
                            setRegister('intake')
                            setAddAction(false)
                            setAddJourney(false)
                            setAddOracle(false)
                          }}
                        >
                          Use as new draft
                        </button>
                      )}
                      <button
                        className="secondary"
                        onClick={() => open(row.id, register === 'reports' ? 'report' : null)}
                      >
                        {register === 'reports' ? 'Open report' : 'Open ticket'}
                      </button>
                    </div>
                  ))}
                {!rows.length && (
                  <EmptyState art="no-runs" title="No tickets yet">
                    Start an authorized inspection to create the first local ticket.
                  </EmptyState>
                )}
              </div>
            </section>
          ) : form && template ? (
            <>
              <div className="intake-layout">
              <form
                id="local-intake"
                key={JSON.stringify(template)}
                className="panel job-form"
                onSubmit={start}
                onInput={(e) => {
                  const field = e.target as HTMLInputElement
                  if (field.name === 'url') setDraft({ key: JSON.stringify(template), url: field.value })
                }}
              >
                <h2>New local inspection</h2>
                <label>
                  Service package
                  <select
                    value={service}
                    onChange={(e) => {
                      const preset = e.target.value as typeof service
                      setService(preset)
                      if (preset === 'quick') {
                        setFull(false)
                        setAgentsChoice(false)
                        setRoles(['wrench', 'polish'])
                        setAddAction(false)
                        setAddOracle(false)
                        setAddJourney(false)
                      }
                      if (preset === 'full') {
                        setFull(true)
                        setRoles([...specialists])
                      }
                    }}
                  >
                    <option value="custom">Custom inspection</option>
                    <option value="quick">Quick inspection · baseline only</option>
                    <option value="full">Full service · all specialists</option>
                    {rerunSuite && <option value="retest">Regression retest · prior suite</option>}
                  </select>
                </label>
                <CrewPicker
                  roles={roles}
                  change={(next) => {
                    setService('custom')
                    setRoles(next)
                  }}
                />
                <label>
                  Job name
                  <input name="name" required maxLength={160} defaultValue={template.name} />
                </label>
                <label>
                  Target URL
                  <input name="url" type="url" required defaultValue={template.url} />
                </label>
                <label>
                  Test objective
                  <input name="goal" required maxLength={160} defaultValue={template.goal} />
                </label>
                <p hidden={service === 'quick'}>
                  The loaded suite defines the assertions
                  {template.action ? ' for “' + template.action.button + '”' : ''} and{' '}
                  {template.journeys.length} shopper journeys.
                </p>
                <details>
                  <summary>Review planned checks</summary>
                  <ul>
                    {roles.includes('wrench') && <li>Wrench · load the entry document.</li>}
                    {roles.includes('polish') && (
                      <li>
                        Polish · measure overflow at 375px and 1440px and check image alternatives.
                      </li>
                    )}
                    {service !== 'quick' && roles.includes('wrench') && template.action && (
                      <li>
                        Click “{template.action.button}” and expect the heading “
                        {template.action.heading}”. Replay state:{' '}
                        {template.replay_state ?? 'unknown'}.
                      </li>
                    )}
                    {service !== 'quick' &&
                      roles.includes('scout') &&
                      template.journeys.map((j) => (
                        <li key={j.persona + j.path}>
                          Follow “{j.link}” to {j.path} and expect “{j.heading}”.
                        </li>
                      ))}
                    {service !== 'quick' && roles.includes('wrench') && template.product_oracle && (
                      <li>
                        {template.product_oracle.requirement}: {template.product_oracle.unit_price}{' '}
                        × {template.product_oracle.quantity} = {template.product_oracle.subtotal}.
                      </li>
                    )}
                    {service !== 'quick' &&
                      roles.includes('wrench') &&
                      template.oracles?.map((o) => (
                        <li key={o.id}>{oracleSummary(o, template.replay_state)}</li>
                      ))}
                    {fullCheckup && (
                      <li>
                        Full check-up: leaked keys, exposed files, headers, CORS, cookies, CSRF, private
                        pages, forms, API failures, loading states, console errors, mobile layout,
                        accessibility and load speed
                        {chosenTier >= 3 ? ', plus injection and sign-in rate-limit probes' : ''}.
                      </li>
                    )}
                    {agents && (
                      <li>
                        The AI crew plans up to six exploration cards and may propose up to three extra
                        checks each; the engine verifies every one twice.
                      </li>
                    )}
                  </ul>
                </details>
                {service !== 'quick' && roles.includes('wrench') && !template.action && (
                  <fieldset>
                    <legend>Button behavior</legend>
                    <label className="checkrow">
                      <input
                        type="checkbox"
                        checked={addAction}
                        onChange={(e) => setAddAction(e.target.checked)}
                      />
                      Check an in-page button
                    </label>
                    {addAction && (
                      <>
                        <label>
                          Button name
                          <input name="buttonName" required maxLength={160} />
                        </label>
                        <label>
                          Heading expected after clicking
                          <input name="actionHeading" required maxLength={160} />
                        </label>
                        <label className="checkrow">
                          <input type="checkbox" name="stateless" />
                          This fixture starts in the same state for each click. Allow independent
                          replay.
                        </label>
                      </>
                    )}
                  </fieldset>
                )}
                {service !== 'quick' && roles.includes('scout') && template.journeys.length < 2 && (
                  <fieldset>
                    <legend>Navigation</legend>
                    <label className="checkrow">
                      <input
                        type="checkbox"
                        checked={addJourney}
                        onChange={(e) => setAddJourney(e.target.checked)}
                      />
                      Check a navigation journey
                    </label>
                    {addJourney && (
                      <>
                        <label>
                          User role
                          <input name="journeyPersona" required maxLength={160} />
                        </label>
                        <label>
                          Link name
                          <input name="journeyLink" required maxLength={160} />
                        </label>
                        <label>
                          Destination path
                          <input
                            name="journeyPath"
                            required
                            maxLength={250}
                            placeholder="/orders"
                            pattern="/(?!/)[^?#\\]*"
                          />
                        </label>
                        <label>
                          Heading expected at destination
                          <input name="journeyHeading" required maxLength={160} />
                        </label>
                      </>
                    )}
                  </fieldset>
                )}
                {service !== 'quick' && roles.includes('wrench') && (
                  <fieldset>
                    <legend>Business rule</legend>
                    {!template.product_oracle && (
                      <label className="checkrow">
                        <input
                          type="checkbox"
                          checked={addOracle}
                          onChange={(event) => setAddOracle(event.target.checked)}
                        />
                        Verify a subtotal against unit price × quantity
                      </label>
                    )}
                    {(template.product_oracle || addOracle) && (
                      <>
                        <label>
                          Requirement source
                          <input
                            name="requirement"
                            required
                            maxLength={160}
                            defaultValue={template.product_oracle?.requirement}
                            placeholder="Checkout requirement 3.2, before tax"
                          />
                        </label>
                        {(['unit_price', 'quantity', 'subtotal'] as const).map((field) => (
                          <label key={field}>
                            {field.replace('_', ' ')} test ID
                            <input
                              name={field}
                              required
                              maxLength={160}
                              defaultValue={template.product_oracle?.[field]}
                            />
                          </label>
                        ))}
                        <p>
                          Use three distinct visible decimal values identified by data-testid on the
                          entry page.
                        </p>
                      </>
                    )}
                  </fieldset>
                )}
                {service !== 'quick' && (
                  <fieldset>
                    <legend>Full check-up</legend>
                    <label className="checkrow">
                      <input
                        type="checkbox"
                        name="full"
                        checked={fullCheckup}
                        disabled={agents}
                        onChange={(e) => setFull(e.target.checked)}
                      />
                      Check security, reliability, accessibility and performance (about 40 checks)
                    </label>
                    {fullCheckup && (
                      <>
                        <label>
                          Permission level
                          <select name="tier" value={chosenTier} onChange={(e) => setTier(Number(e.target.value))}>
                            {tiers.map((t) => (
                              <option key={t.value} value={t.value}>
                                {t.value} · {t.label}
                              </option>
                            ))}
                          </select>
                        </label>
                        <p className={chosenTier >= 2 ? 'notice' : 'hint'}>{tiers[chosenTier].detail}</p>
                        <label>
                          Pages only signed-in users should see
                          <input
                            name="protected"
                            maxLength={500}
                            placeholder="/admin, /dashboard"
                            defaultValue={template.protected_paths?.join(', ')}
                          />
                        </label>
                        {config.project ? (
                          <label className="checkrow">
                            <input type="checkbox" name="useProject" defaultChecked={template.use_project ?? true} />
                            Also read the project folder “{config.project}” (read-only: keys, .env, git
                            history, database rules)
                          </label>
                        ) : (
                          <p className="hint">
                            Choose a project folder in the desktop setup to add code checks for keys, .env
                            files and database rules.
                          </p>
                        )}
                      </>
                    )}
                  </fieldset>
                )}
                {service !== 'quick' && (
                  <fieldset>
                    <legend>AI crew</legend>
                    {config.crew ? (
                      <>
                        <label className="checkrow">
                          <input
                            type="checkbox"
                            name="agents"
                            checked={agents}
                            onChange={(e) => setAgentsChoice(e.target.checked)}
                          />
                          Let the crew explore and propose extra checks ({config.crew.provider} ·{' '}
                          {config.crew.model})
                        </label>
                        {agents && (
                          <p className="notice">
                            Sends page text with secrets redacted
                            {config.crew.vision ? ', screenshots' : ''}
                            {config.project ? ' and code excerpts' : ''} to {config.crew.provider} using
                            your own key. Every finding is still decided by the browser engine, never by
                            the model.
                          </p>
                        )}
                      </>
                    ) : (
                      <p className="hint">
                        Add your own model key in the desktop setup (Gemini, OpenAI, Anthropic, OpenRouter or
                        Ollama) to let the crew explore.
                      </p>
                    )}
                  </fieldset>
                )}
                {config.hosted_ai && (
                  <p className="notice">
                    Hosted Foreman sends check IDs and aggregate control counts to the configured
                    model.
                  </p>
                )}
                <label className="checkrow">
                  <input type="checkbox" name="screenshots" defaultChecked={template.screenshots} />
                  Save local failure and replay screenshots
                </label>
              </form>
              <aside className="intake-aside" aria-label="Ticket preview">
                <section className="panel ticket-preview">
                  <h2>Ticket preview</h2>
                  <dl>
                    <div>
                      <dt>Website</dt>
                      <dd className="mono">
                        {draft.key === JSON.stringify(template) ? draft.url || 'Not entered' : template.url}
                      </dd>
                    </div>
                    <div>
                      <dt>Crew</dt>
                      <dd className="crew-faces">
                        {roles.map((role) => (
                          <img key={role} src={portrait(role)} alt={crew[role].name} title={crew[role].name} />
                        ))}
                        <span>{roles.length} of {specialists.length}</span>
                      </dd>
                    </div>
                    <div>
                      <dt>Checks</dt>
                      <dd>{fullCheckup ? 'Full check-up · about 40' : service === 'quick' ? 'Quick baseline' : 'Declared checks'}</dd>
                    </div>
                    {fullCheckup && (
                      <div>
                        <dt>Permission</dt>
                        <dd>
                          Level {chosenTier} · {tiers[chosenTier].label}
                        </dd>
                      </div>
                    )}
                    <div>
                      <dt>Project folder</dt>
                      <dd className={config.project ? '' : 'off'}>
                        {config.project ? config.project.split(/[\\/]/).filter(Boolean).pop() + ' · read only' : 'Not granted'}
                      </dd>
                    </div>
                    <div>
                      <dt>AI crew</dt>
                      <dd className={agents ? '' : 'off'}>
                        {agents && config.crew ? config.crew.provider + ' · ' + config.crew.model : 'Off'}
                      </dd>
                    </div>
                  </dl>
                  <label className="checkrow">
                    <input form="local-intake" required type="checkbox" name="authorized" />I authorize this local
                    inspection.
                  </label>
                  <button form="local-intake" className="primary" disabled={busy}>
                    <Play size={15} />
                    Start local inspection
                  </button>
                </section>
                <section className="panel recent-runs">
                  <header>
                    <h2>
                      <History size={16} />
                      Recent runs
                    </h2>
                    {rows.length > 0 && (
                      <button className="link-button" onClick={() => setRegister('runs')}>
                        All runs <ArrowRight size={14} />
                      </button>
                    )}
                  </header>
                  {rows.slice(0, 5).map((row) => (
                    <button className="history-row" key={row.id} onClick={() => open(row.id)}>
                      <strong>{row.suite.name}</strong>
                      <span className={'run-state ' + row.status}>{row.status}</span>
                      <small>{new Date(row.started * 1000).toLocaleString()}</small>
                    </button>
                  ))}
                  {!rows.length && (
                    <EmptyState art="no-runs" title="No runs yet" compact>
                      Your first inspection lands here with its verdict and report.
                    </EmptyState>
                  )}
                </section>
              </aside>
              </div>
            </>
          ) : record && view && snap && reportPage ? (
            <>
              <ReportPage
                report={snap.report}
                terminal={view.terminal}
                open={setDetail}
                reproduce={(id) => void client.reproduction(snap.id, id).catch((e) => setError(message(e)))}
                back={() => setReportPage(false)}
              />
              {detail && typeof detail === 'object' && (
                <Dialog title={detail.issue ?? detail.title} close={() => setDetail(null)}>
                  <Evidence check={detail} loadEvidence={loadEvidence} />
                </Dialog>
              )}
            </>
          ) : record && view && snap ? (
            <>
              <Workspace
                r={record}
                v={view}
                pick={(who) => (who === 'car' ? setReportPage(true) : setDetail(who))}
                finding={setDetail}
                report={() => {
                  setDetail(null)
                  setReportPage(true)
                }}
                rerun={() => {
                  setAgentsChoice(!!snap.suite.agents)
                  setFull(undefined)
                  setTier(undefined)
                  setRoles(snap.suite.mechanics ?? specialists)
                  setRegister('intake')
                  setService('retest')
                  setRerunSuite(snap.suite)
                  setAddAction(false)
                  setAddJourney(false)
                  setForm(true)
                }}
                cancel={() => setDetail('cancel')}
              />
              {detail && (
                <Dialog
                  docked={detail !== 'cancel'}
                  title={
                    typeof detail === 'object'
                      ? (detail.issue ?? detail.title)
                      : detail === 'cancel'
                          ? 'Cancel local inspection?'
                          : crew[detail].name
                  }
                  close={() => setDetail(null)}
                >
                  {typeof detail === 'object' ? (
                    <Evidence check={detail} loadEvidence={loadEvidence} />
                  ) : detail === 'cancel' ? (
                    <div className="details">
                      <p>Completed observations will be retained.</p>
                      <button className="primary" onClick={cancel}>
                        Cancel inspection
                      </button>
                    </div>
                  ) : (
                    <WorkerDetails
                      role={detail}
                      record={record}
                      view={view}
                      open={setDetail}
                      loadEvidence={loadEvidence}
                    />
                  )}
                </Dialog>
              )}
            </>
          ) : (
            <p role="status">Connecting to the inspection…</p>
          )}
        </main>
      </div>
    </div>
  )
}
