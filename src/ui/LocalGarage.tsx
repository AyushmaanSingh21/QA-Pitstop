import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react'
import { History, Play, Warehouse } from 'lucide-react'
import { crew, type Check, type Role } from '../inspection/model'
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
import { ReportView } from './Report'
import { Workspace } from './Workspace'
import { Evidence, WorkerDetails } from './Details'
import { Dialog } from './Dialog'
import { inspect } from './context'

type Detail = Role | 'report' | 'cancel' | Check | null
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
  const [form, setForm] = useState(true)
  const [full, setFull] = useState<boolean>()
  const [agentsChoice, setAgentsChoice] = useState<boolean>()
  const [tier, setTier] = useState<number>()
  const [rerunSuite, setRerunSuite] = useState<Suite>()
  const template = rerunSuite ?? config?.suite
  const agents = !!config?.crew && (agentsChoice ?? !!template?.agents)
  const fullCheckup = agents || (full ?? (template?.catalogue === 'full' || !!config?.crew))
  const chosenTier = tier ?? template?.tier ?? 1
  const client = useMemo(() => localClient(token), [token])
  const loadEvidence = useCallback(
    (name: string) => client.evidence(active, name),
    [client, active],
  )
  const history = useCallback(async () => setRows(await client.json<Row[]>('jobs')), [client])
  useEffect(() => {
    const desktop = (window as Window & {pitstopDesktop?: {token:()=>Promise<string>}}).pitstopDesktop
    if (!desktop) return
    let active = true
    void desktop.token().then(async secret => {
      const settings = await localClient(secret).json<Config>('config')
      if (active) {setToken(secret); setConfig(settings)}
    }).catch(() => {if(active)setError('Desktop pairing failed. Reopen the garage or enter a runner token.')})
    return () => { active = false }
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
        window.clearTimeout(retry)
        retry = window.setTimeout(connect, 500)
      }
    }
    async function connect() {
      stop?.()
      try {
        const snapshot = await client.json<JobSnapshot>('jobs/' + active)
        if (disposed) return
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

  function open(id: string) {
    setActive(id)
    setForm(false)
    setDetail(null)
    setError('')
  }
  async function start(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!template || busy) return
    const data = new FormData(event.currentTarget)
    const suite: Suite = {
      ...template,
      url: String(data.get('url')),
      name: String(data.get('name')),
      goal: String(data.get('goal')),
      screenshots: data.has('screenshots'),
      action: data.has('buttonName')
        ? { button: String(data.get('buttonName')), heading: String(data.get('actionHeading')) }
        : template.action,
      replay_state: data.has('buttonName')
        ? (data.has('stateless') ? 'stateless_fixture' : 'unknown')
        : template.replay_state,
      journeys: data.has('journeyLink') ? [...template.journeys, {
        persona: String(data.get('journeyPersona')), link: String(data.get('journeyLink')),
        path: String(data.get('journeyPath')), heading: String(data.get('journeyHeading')),
      }] : template.journeys,
      product_oracle: data.has('requirement') ? {
        version:1, requirement:String(data.get('requirement')), unit_price:String(data.get('unit_price')),
        quantity:String(data.get('quantity')), subtotal:String(data.get('subtotal')),
      } : null,
      catalogue: fullCheckup ? 'full' : 'basic',
      tier: chosenTier as Suite['tier'],
      use_project: fullCheckup && data.has('useProject'),
      agents: fullCheckup && agents,
      protected_paths: String(data.get('protected') ?? '').split(/[\s,]+/).filter(path => path.startsWith('/')).slice(0, 10),
      // A rerun replays the crew's earlier checks, unless the crew is exploring again and may re-propose them.
      proposed: agents ? [] : (template.proposed ?? []),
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
    <>
      <header className="topbar">
        <div className="top-inner">
          <span className="brand">
            <Warehouse />
            PITSTOP QA
          </span>
          <span>Local runner</span>
          {config && (
            <button
              className="primary new-job"
              onClick={() => {
                setRerunSuite(undefined)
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
        </div>
      </header>
      <main>
        <div className="page-title">
          <div>
            <h1>
              Service garage<span className="title-dot">.</span>
            </h1>
            <p>{config?.origin ?? 'Connect to the runner on this device.'}</p>
          </div>
          <span className="state-tag">Local Chromium</span>
        </div>
        {error && (
          <p className="notice" role="alert">
            {error}
          </p>
        )}
        {!config ? (
          <form className="panel job-form" onSubmit={pair}>
            <label>
              Runner token
              <input type="password" name="token" required autoComplete="off" />
            </label>
            <button className="primary">Connect runner</button>
          </form>
        ) : form && template ? (
          <>
            <form key={JSON.stringify(template)} className="panel job-form" onSubmit={start}>
              <h2>New local inspection</h2>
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
              <p>
                The loaded suite defines the assertions
                {template.action ? ' for “' + template.action.button + '”' : ''} and{' '}
                {template.journeys.length} shopper journeys.
              </p>
              <details><summary>Review planned checks</summary><ul>
                <li>Load the entry document, measure overflow at 375px and 1440px, and check image text alternatives.</li>
                {fullCheckup && <li>Full check-up: leaked keys, exposed files, headers, CORS, cookies, CSRF, private pages, forms, API failures, loading states, console errors, mobile layout, accessibility and load speed{chosenTier >= 3 ? ', plus injection and sign-in rate-limit probes' : ''}.</li>}
                {agents && <li>The AI crew plans up to six exploration cards and may propose up to three extra checks each; the engine verifies every one twice.</li>}
                {template.action && <li>Click “{template.action.button}” and expect the heading “{template.action.heading}”. Replay state: {template.replay_state ?? 'unknown'}.</li>}
                {template.journeys.map(j=><li key={j.persona+j.path}>Follow “{j.link}” to {j.path} and expect “{j.heading}”.</li>)}
                {template.product_oracle && <li>{template.product_oracle.requirement}: {template.product_oracle.unit_price} × {template.product_oracle.quantity} = {template.product_oracle.subtotal}.</li>}
                {template.oracles?.map(o=><li key={o.id}>{oracleSummary(o, template.replay_state)}</li>)}
              </ul></details>
              {!template.action && <fieldset>
                <legend>Button behavior</legend>
                <label className="checkrow"><input type="checkbox" checked={addAction} onChange={e => setAddAction(e.target.checked)} />Check an in-page button</label>
                {addAction && <>
                  <label>Button name<input name="buttonName" required maxLength={160} /></label>
                  <label>Heading expected after clicking<input name="actionHeading" required maxLength={160} /></label>
                  <label className="checkrow"><input type="checkbox" name="stateless" />This fixture starts in the same state for each click. Allow independent replay.</label>
                </>}
              </fieldset>}
              {template.journeys.length < 2 && <fieldset>
                <legend>Navigation</legend>
                <label className="checkrow"><input type="checkbox" checked={addJourney} onChange={e => setAddJourney(e.target.checked)} />Check a navigation journey</label>
                {addJourney && <>
                  <label>User role<input name="journeyPersona" required maxLength={160} /></label>
                  <label>Link name<input name="journeyLink" required maxLength={160} /></label>
                  <label>Destination path<input name="journeyPath" required maxLength={250} placeholder="/orders" pattern="/(?!/)[^?#\\]*" /></label>
                  <label>Heading expected at destination<input name="journeyHeading" required maxLength={160} /></label>
                </>}
              </fieldset>}
              <fieldset><legend>Business rule</legend>
                {!template.product_oracle && <label className="checkrow"><input type="checkbox" checked={addOracle} onChange={event=>setAddOracle(event.target.checked)}/>Verify a subtotal against unit price × quantity</label>}
                {(template.product_oracle || addOracle) && <>
                  <label>Requirement source<input name="requirement" required maxLength={160} defaultValue={template.product_oracle?.requirement} placeholder="Checkout requirement 3.2, before tax"/></label>
                  {(['unit_price','quantity','subtotal'] as const).map(field=><label key={field}>{field.replace('_',' ')} test ID<input name={field} required maxLength={160} defaultValue={template.product_oracle?.[field]}/></label>)}
                  <p>Use three distinct visible decimal values identified by data-testid on the entry page.</p>
                </>}
              </fieldset>
              <fieldset>
                <legend>Full check-up</legend>
                <label className="checkrow"><input type="checkbox" name="full" checked={fullCheckup} disabled={agents}
                  onChange={e => setFull(e.target.checked)} />Check security, reliability, accessibility and performance (about 40 checks)</label>
                {fullCheckup && <>
                  <label>Permission level
                    <select name="tier" value={chosenTier} onChange={e => setTier(Number(e.target.value))}>
                      {tiers.map(t => <option key={t.value} value={t.value}>{t.value} · {t.label}</option>)}
                    </select>
                  </label>
                  <p className={chosenTier >= 2 ? 'notice' : 'hint'}>{tiers[chosenTier].detail}</p>
                  <label>Pages only signed-in users should see
                    <input name="protected" maxLength={500} placeholder="/admin, /dashboard"
                      defaultValue={template.protected_paths?.join(', ')} />
                  </label>
                  {config.project ? (
                    <label className="checkrow"><input type="checkbox" name="useProject" defaultChecked={template.use_project ?? true} />
                      Also read the project folder “{config.project}” (read-only: keys, .env, git history, database rules)</label>
                  ) : (
                    <p className="hint">Choose a project folder in the desktop setup to add code checks for keys, .env files and database rules.</p>
                  )}
                </>}
              </fieldset>
              {config.hosted_ai && (
                <p className="notice">
                  Hosted Foreman sends check IDs and aggregate control counts to the configured
                  model.
                </p>
              )}
              <fieldset>
                <legend>AI crew</legend>
                {config.crew ? <>
                  <label className="checkrow"><input type="checkbox" name="agents" checked={agents}
                    onChange={e => setAgentsChoice(e.target.checked)} />Let the crew explore and propose extra checks ({config.crew.provider} · {config.crew.model})</label>
                  {agents && <p className="notice">
                    Sends page text with secrets redacted{config.crew.vision ? ', screenshots' : ''}{config.project ? ' and code excerpts' : ''} to {config.crew.provider} using your own key.
                    Every finding is still decided by the browser engine, never by the model.
                  </p>}
                </> : <p className="hint">Add your own model key in the desktop setup (Gemini, OpenAI, Anthropic, OpenRouter or Ollama) to let the crew explore.</p>}
              </fieldset>
              <label className="checkrow">
                <input type="checkbox" name="screenshots" defaultChecked={template.screenshots} />
                Save local failure and replay screenshots
              </label>
              <label className="checkrow">
                <input required type="checkbox" name="authorized" />I authorize this local
                inspection.
              </label>
              <button className="primary" disabled={busy}>
                <Play size={15} />
                Start local inspection
              </button>
            </form>
            <section className="panel history">
              <header className="panel-head">
                <div>
                  <History />
                  <h2>Local job history</h2>
                </div>
              </header>
              {rows.map((row) => (
                <button className="history-row" key={row.id} onClick={() => open(row.id)}>
                  <strong>{row.suite.name}</strong>
                  <span>{row.status}</span>
                  <span>{new Date(row.started * 1000).toLocaleString()}</span>
                </button>
              ))}
            </section>
          </>
        ) : record && view && snap ? (
          <>
            <Workspace
              r={record}
              v={view}
              pick={(who) => setDetail(who === 'car' ? 'report' : who)}
              finding={setDetail}
              report={() => setDetail('report')}
              rerun={() => {
                setRerunSuite(snap.suite)
                setAgentsChoice(!!snap.suite.agents)
                setFull(undefined)
                setTier(undefined)
                setAddAction(false)
                setAddJourney(false)
                setForm(true)
              }}
              cancel={() => setDetail('cancel')}
            />
            {detail && (
              <Dialog
                title={
                  typeof detail === 'object'
                    ? (detail.issue ?? detail.title)
                    : detail === 'report'
                      ? 'Service report'
                      : detail === 'cancel'
                        ? 'Cancel local inspection?'
                        : crew[detail].name
                }
                close={() => setDetail(null)}
              >
                {typeof detail === 'object' ? (
                  <Evidence check={detail} loadEvidence={loadEvidence} />
                ) : detail === 'report' ? (
                  <ReportView report={snap.report} terminal={view.terminal} open={setDetail}
                    reproduce={id => void client.reproduction(snap.id, id).catch(e => setError(message(e)))} />
                ) : detail === 'cancel' ? (
                  <div className="details">
                    <p>Completed observations will be retained.</p>
                    <button className="primary" onClick={cancel}>
                      Cancel inspection
                    </button>
                  </div>
                ) : (
                  <WorkerDetails role={detail} record={record} view={view} open={setDetail} loadEvidence={loadEvidence} />
                )}
              </Dialog>
            )}
          </>
        ) : (
          <p role="status">Connecting to the inspection…</p>
        )}
      </main>
    </>
  )
}
