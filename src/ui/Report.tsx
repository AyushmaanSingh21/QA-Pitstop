import { useState, type ComponentType } from 'react'
import {
  ArrowLeft,
  Cog,
  Copy,
  Download,
  Lightbulb,
  LockKeyhole,
  Navigation,
  Disc3,
  type LucideProps,
} from 'lucide-react'
import { crew, type Check, type Specialist } from '../inspection/model'
import {
  coverageLines,
  exportFixPrompt,
  exportReport,
  exportSuite,
  groupChecks,
  type LiveReport,
} from '../inspection/local'
import { EmptyState } from './EmptyState'

const tone: Record<string, string> = { 'Ready to ship': 'ready', 'Not yet': 'not-yet', "Couldn't tell": 'unknown' }

function owner(role: string) {
  return role in crew ? crew[role as Specialist].name : role
}

/** The car's systems. Each check lands on the part of the car its category damages. */
type System = 'locks' | 'engine' | 'lights' | 'steering' | 'tyres'
type Health = 'wrecked' | 'damaged' | 'unsure' | 'ok' | 'idle'
const systems: {
  id: System
  name: string
  covers: string
  icon: ComponentType<LucideProps>
  pin: [number, number]
}[] = [
  { id: 'locks', name: 'Locks', covers: 'Keys, private files, access, CORS, injection', icon: LockKeyhole, pin: [22, 50] },
  { id: 'engine', name: 'Engine', covers: 'Pages load, buttons work, errors, API failures', icon: Cog, pin: [70, 50] },
  { id: 'lights', name: 'Lights and bodywork', covers: 'Mobile layout, image text, accessibility', icon: Lightbulb, pin: [84, 17] },
  { id: 'steering', name: 'Steering', covers: 'Links and journeys reach the right page', icon: Navigation, pin: [42, 50] },
  { id: 'tyres', name: 'Tyres', covers: 'Load speed and page weight', icon: Disc3, pin: [62, 90] },
]
/** Pin positions (left %, top %) per car picture. The painted verdict cars share a canvas but
 * not a camera: "ready" is top-down, "not-yet" and "unknown" are three-quarter views, so each
 * pin sits on the part of that picture which shows the system (and its painted damage). */
type CarArt = 'ready' | 'not-yet' | 'unknown' | 'pixel'
const pins: Record<CarArt, Record<System, [number, number]>> = {
  ready: { locks: [38, 50], steering: [52, 50], engine: [74, 50], lights: [91, 31], tyres: [75, 79] },
  'not-yet': { locks: [45, 80], steering: [57, 47], engine: [79, 37], lights: [89, 32], tyres: [76, 83] },
  unknown: { locks: [51, 72], steering: [58, 52], engine: [72, 60], lights: [90, 39], tyres: [78, 82] },
  pixel: Object.fromEntries(systems.map(({ id, pin }) => [id, pin])) as Record<System, [number, number]>,
}
function systemOf(check: Check): System {
  const category = (check.category ?? '').toLowerCase()
  if (category === 'performance') return 'tyres'
  if (category === 'accessibility' || category === 'responsive design' || check.owner === 'polish') return 'lights'
  if (check.owner === 'scout') return 'steering'
  if (check.owner === 'locksmith' || check.surface === 'project') return 'locks'
  return 'engine'
}
function health(checks: Check[]): Health {
  if (checks.some((c) => c.result === 'failed' && c.severity === 'High')) return 'wrecked'
  if (checks.some((c) => c.result === 'failed')) return 'damaged'
  if (checks.some((c) => c.result === 'inconclusive' || c.result === 'blocked')) return 'unsure'
  return checks.some((c) => c.result === 'passed') ? 'ok' : 'idle'
}
const healthText: Record<Health, string> = {
  wrecked: 'Broken',
  damaged: 'Damaged',
  unsure: 'Needs a look',
  ok: 'Good',
  idle: 'Not run',
}

function Finding({ check, explain, open }: { check: Check; explain?: string; open: (c: Check) => void }) {
  return (
    <details className="report-finding">
      <summary>
        <span className={'severity ' + (check.severity ?? 'medium').toLowerCase()}>{check.severity ?? 'Medium'}</span>
        <strong>{check.title}</strong>
        <span className="confidence">{check.confidence ?? check.result}</span>
      </summary>
      <p>{check.actual}</p>
      {explain && (
        <p className="crew-explain">
          <b>Crew Chief:</b> {explain}
        </p>
      )}
      {!!check.details?.length && (
        <ul className="where">
          {check.details.slice(0, 8).map((d) => (
            <li key={d}>{d}</li>
          ))}
        </ul>
      )}
      {check.why && (
        <p>
          <b>Why it matters</b> {check.why}
        </p>
      )}
      {check.fix && (
        <p>
          <b>How to fix</b> {check.fix}
        </p>
      )}
      <p className="finding-foot">
        <span>
          {check.surface === 'project' ? 'Found in your code' : check.path}
          {check.proposed_by ? ' · proposed by ' + owner(check.proposed_by) : ''}
        </span>
        {check.surface !== 'project' && (
          <button className="secondary" onClick={() => open(check)}>
            Open evidence
          </button>
        )}
      </p>
    </details>
  )
}

/** Top-down coupe with a pin on each system; smoke rises when the engine is hurt.
 * Painted verdict art (car-ready, car-not-yet, car-unknown) replaces the pixel coupe when it is installed. */
function DamagedCar({
  state,
  focus,
  pick,
  mood,
}: {
  state: Record<System, Health>
  focus: System | null
  pick: (s: System) => void
  mood: string
}) {
  const hurt = Object.values(state).filter((h) => h === 'wrecked' || h === 'damaged').length
  const [missing, setMissing] = useState<string[]>([])
  const art = '/art/v2/report/car-' + mood + '.png'
  const painted = !missing.includes(art)
  const layout: CarArt = painted && mood in pins ? (mood as CarArt) : 'pixel'
  const engine = pins[layout].engine
  // The painted "not yet" car already smokes; elsewhere smoke rises from the engine pin.
  const smoking = (state.engine === 'wrecked' || state.engine === 'damaged') && layout !== 'not-yet'
  return (
    <div className={'damage-car hurt-' + Math.min(hurt, 3) + (painted ? ' painted' : '')} data-car={layout}>
      <div className="car-body">
        <img
          src={painted ? art : '/art/v2/report/car-top.png'}
          onError={() => setMissing((m) => (m.includes(art) ? m : [...m, art]))}
          alt=""
        />
        {smoking && (
          <span className="smoke" aria-hidden="true" style={{ left: engine[0] + '%', top: engine[1] - 12 + '%' }}>
            <i />
            <i />
            <i />
          </span>
        )}
        {systems.map(({ id, name, icon: Icon }) => {
          const [left, top] = pins[layout][id]
          return (
            <button
              key={id}
              className={'car-pin ' + state[id] + (focus === id ? ' focused' : '')}
              style={{ left: left + '%', top: top + '%' }}
              onClick={() => pick(id)}
              aria-label={name + ': ' + healthText[state[id]]}
            >
              <Icon size={15} strokeWidth={2.4} />
            </button>
          )
        })}
      </div>
    </div>
  )
}

export function ReportPage({
  report,
  terminal,
  open,
  reproduce,
  back,
}: {
  report: LiveReport
  terminal: boolean
  open: (check: Check) => void
  reproduce: (oracleId: string) => void
  back: () => void
}) {
  const [copied, setCopied] = useState('')
  const [focus, setFocus] = useState<System | null>(null)
  const groups = groupChecks(report.checks)
  const explain = new Map(report.summary?.explanations.map((e) => [e.check_id, e.explanation]))
  const readiness = report.readiness
  const bySystem = Object.fromEntries(
    systems.map(({ id }) => [id, report.checks.filter((c) => c.result !== 'not_applicable' && systemOf(c) === id)]),
  ) as Record<System, Check[]>
  const state = Object.fromEntries(systems.map(({ id }) => [id, health(bySystem[id])])) as Record<System, Health>
  const shown = (checks: Check[]) => (focus ? checks.filter((c) => systemOf(c) === focus) : checks)
  const list = (title: string, checks: Check[], hint: string) =>
    !!shown(checks).length && (
      <section className="report-group">
        <h3>
          {title} <span className="count">{shown(checks).length}</span>
        </h3>
        <p className="hint">{hint}</p>
        {shown(checks).map((c) => (
          <Finding key={c.id} check={c} explain={explain.get(c.id)} open={open} />
        ))}
      </section>
    )
  async function copyPrompt() {
    try {
      await navigator.clipboard.writeText(report.fix_prompt ?? '')
      setCopied('Prompt copied. Paste it into Claude Code, Cursor, Codex or your AI builder.')
    } catch {
      setCopied('Clipboard unavailable. Use Download prompt.')
    }
  }
  const counts = Object.entries(report.counts)
    .filter(([, v]) => v)
    .map(([k, v]) => v + ' ' + k.replace('_', ' '))
    .join(' · ')
  return (
    <section className="report-page" aria-label="Service report">
      <header className="report-top">
        <button className="secondary" onClick={back}>
          <ArrowLeft size={15} />
          Back to floor
        </button>
        <div className="report-title">
          <h2>{report.suite.name}</h2>
          <p className="mono">{report.scope}</p>
        </div>
        {terminal && (
          <div className="action-row">
            <button className="secondary" onClick={() => exportReport(report)}>
              <Download size={15} />
              Export Markdown
            </button>
            <button className="secondary" onClick={() => exportSuite(report)}>
              <Download size={15} />
              Export replay suite
            </button>
          </div>
        )}
      </header>

      <div className={'report-hero panel ' + (readiness ? (tone[readiness.label] ?? 'unknown') : 'unknown')}>
        <div className="verdict" role="status">
          <span className="verdict-question">Ready to deploy?</span>
          <strong>{!terminal ? 'Still inspecting' : (readiness?.label ?? report.verdict)}</strong>
          <p>
            {!terminal
              ? 'The report fills in as checks finish.'
              : (readiness?.reason ?? 'The engine verdict below covers the checks that ran.')}
          </p>
          <p className="report-counts">{counts}</p>
          <small>
            Engine verdict: {report.verdict} · {Math.round(report.duration_seconds)} s
          </small>
          {report.summary && (
            <div className="crew-summary">
              <b>AI summary · {report.summary.written_by}</b>
              <p>{report.summary.headline}</p>
              <small>Explains results in plain words. It never changes a result; the engine decides those.</small>
            </div>
          )}
        </div>
        <DamagedCar
          state={state}
          focus={focus}
          mood={!terminal ? 'unknown' : readiness ? (tone[readiness.label] ?? 'unknown') : 'unknown'}
          pick={(s) => setFocus(focus === s ? null : s)}
        />
        <ul className="systems" aria-label="Car systems">
          {systems.map(({ id, name, covers }) => {
            const checks = bySystem[id]
            const broken = state[id] === 'wrecked' || state[id] === 'damaged'
            const failed = checks.filter((c) => c.result === 'failed').length
            return (
              <li key={id}>
                <button
                  className={'system ' + state[id]}
                  aria-pressed={focus === id}
                  onClick={() => setFocus(focus === id ? null : id)}
                >
                  <span className="system-icon">
                    <img src={'/art/v2/report/system-' + id + (broken ? '-broken' : '-ok') + '.png'} alt="" />
                  </span>
                  <span className="system-name">
                    <b>{name}</b>
                    <small>{covers}</small>
                  </span>
                  <span className="system-state">
                    {healthText[state[id]]}
                    <small>{checks.length ? (failed ? failed + ' of ' + checks.length + ' failed' : checks.length + (checks.length === 1 ? ' check' : ' checks')) : 'none planned'}</small>
                  </span>
                </button>
              </li>
            )
          })}
        </ul>
      </div>

      <div className="report-columns">
        <div className="report-findings">
          {focus && (
            <p className="filter-note">
              Showing {systems.find((s) => s.id === focus)?.name.toLowerCase()} only.{' '}
              <button className="link-button" onClick={() => setFocus(null)}>
                Show every system
              </button>
            </p>
          )}
          {list(
            'Fix these',
            groups.fix,
            '"Confirmed twice" means a fresh browser saw it again. "Found in code" comes from reading your project.',
          )}
          {list('Probably broken', groups.seenOnce, 'Failed once but could not be replayed safely. Check these by hand.')}
          {list('Needs your review', groups.review, 'PitStop found something it cannot judge alone, such as raw HTML that may hold user input.')}
          {terminal
            ? list("Couldn't test", groups.untested, 'A page, permission or resource was unavailable, so these were not settled.')
            : (
              <EmptyState art="in-progress" title="The crew is still under the car">
                {groups.untested.length} checks are still to run. Findings appear here as each one finishes.
              </EmptyState>
            )}
          {!groups.fix.length && terminal && (
            <EmptyState art="all-clear" title="No failed checks">
              Nothing on this car needs a repair right now.
            </EmptyState>
          )}
          {!!shown(groups.passed).length && (
            <details className="report-group">
              <summary>
                Passed <span className="count">{shown(groups.passed).length}</span>
              </summary>
              <ul className="logs">
                {shown(groups.passed).map((c) => (
                  <li key={c.id}>
                    <span className="good">PASS</span>
                    {c.title}: {c.actual}
                  </li>
                ))}
              </ul>
            </details>
          )}
          {!!groups.notApplicable.length && (
            <details className="report-group">
              <summary>
                Not applicable <span className="count">{groups.notApplicable.length}</span>
              </summary>
              <ul>
                {groups.notApplicable.map((c) => (
                  <li key={c.id}>
                    {c.title}: {c.actual}
                  </li>
                ))}
              </ul>
            </details>
          )}
          {report.discovery?.page_graph && (
            <details className="report-group">
              <summary>Route coverage</summary>
              <ul>
                {coverageLines(report.discovery.page_graph).map((line) => (
                  <li key={line}>{line}</li>
                ))}
              </ul>
            </details>
          )}
          {terminal && [...(report.suite.oracles ?? []), ...(report.suite.proposed ?? [])].length > 0 && (
            <div className="action-row">
              {[...(report.suite.oracles ?? []), ...(report.suite.proposed ?? [])].map((o) => (
                <button key={o.id} className="secondary" onClick={() => reproduce(o.id)}>
                  <Download size={15} />
                  Export reproduction: {o.title}
                </button>
              ))}
            </div>
          )}
        </div>

        <aside className="report-side">
          {terminal && report.fix_prompt && (
            <section className="panel fix-prompt">
              <h3>Prompt for your AI coding assistant</h3>
              <p className="hint">
                Paste this into the tool that built your app. It lists every problem with evidence and the fix.
                Secret values are redacted.
              </p>
              <textarea readOnly aria-label="Fix prompt" value={report.fix_prompt} rows={9} />
              <div className="action-row">
                <button className="primary" onClick={copyPrompt}>
                  <Copy size={15} />
                  Copy prompt
                </button>
                <button className="secondary" onClick={() => exportFixPrompt(report)}>
                  <Download size={15} />
                  Download
                </button>
              </div>
              <p role="status">{copied}</p>
            </section>
          )}
          {!!report.manual?.length && (
            <section className="panel side-list">
              <h3>Before you deploy, also check</h3>
              <p className="hint">PitStop can't see these from localhost.</p>
              <ul className="manual">
                {report.manual.map((m) => (
                  <li key={m.title}>
                    <b>{m.title}</b> {m.detail}
                  </li>
                ))}
              </ul>
            </section>
          )}
          {!!(report.notes?.length || report.questions?.length) && (
            <section className="panel side-list">
              <h3>From the crew</h3>
              {!!report.questions?.length && (
                <>
                  <p className="hint">Questions for you. Answers make the next run sharper.</p>
                  <ul>
                    {report.questions.map((q) => (
                      <li key={q.question}>
                        <b>{owner(q.role)}</b> {q.question}
                      </li>
                    ))}
                  </ul>
                </>
              )}
              {!!report.notes?.length && (
                <ul>
                  {report.notes.map((n, i) => (
                    <li key={i}>
                      <b>{owner(n.role)}</b> {n.title}. {n.detail}
                      {n.where ? ' (' + n.where + ')' : ''}
                    </li>
                  ))}
                </ul>
              )}
            </section>
          )}
        </aside>
      </div>
    </section>
  )
}
