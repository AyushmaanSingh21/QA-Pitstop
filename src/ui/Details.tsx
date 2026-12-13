import { useEffect, useState } from 'react'
import { Copy, Download, RotateCcw, Image as ImageIcon } from 'lucide-react'
import { clock, crew, type Check, type Role } from '../inspection/model'
import type { RecordEntry } from '../inspection/store'
import { reportMarkdown, workerTask, type View } from './context'
import { portrait } from './art'

function Artifact({ name, load }: { name: string; load: (name: string) => Promise<Blob> }) {
  const [url, setUrl] = useState('')
  const [error, setError] = useState(false)
  useEffect(() => {
    let active = true,
      objectUrl = ''
    load(name)
      .then((blob) => {
        if (active) {
          objectUrl = URL.createObjectURL(blob)
          setUrl(objectUrl)
        }
      })
      .catch(() => {
        if (active) setError(true)
      })
    return () => {
      active = false
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [load, name])
  return url ? (
    <img src={url} alt={'Captured inspection evidence ' + name} />
  ) : (
    <p>{error ? 'Artifact unavailable.' : 'Loading screenshot…'}</p>
  )
}
export function Evidence({
  check,
  loadEvidence,
}: {
  check: Check
  loadEvidence?: (name: string) => Promise<Blob>
}) {
  return (
    <div className="details">
      <div className="detail-tags">
        <span className={'severity ' + check.severity?.toLowerCase()}>{check.severity}</span>
        <span className="mono">
          {crew[check.owner].name} / {check.path}
        </span>
      </div>
      <h3>Expected behavior</h3>
      <p>{check.expected}</p>
      <h3>Observed behavior</h3>
      <p>{check.actual}</p>
      <h3>Reproduction steps</h3>
      <ol>
        {check.steps.map((s) => (
          <li key={s}>{s}</li>
        ))}
      </ol>
      {check.attempts ? (
        <>
          <h3>Verification · {check.verification}</h3>
          {check.attempts.map((o, index) => (
            <figure key={index}>
              <figcaption>
                {index === 0 ? 'Initial observation' : 'Fresh-context replay'} · {o.status}
              </figcaption>
              <p>{o.actual}</p>
              <p>
                {o.duration_ms} ms · {o.requests} requests · {o.console_errors} console errors ·{' '}
                {o.network_errors} network errors
              </p>
              {o.screenshot && loadEvidence && <Artifact load={loadEvidence} name={o.screenshot} />}
            </figure>
          ))}
        </>
      ) : (
        <>
          <figure>
            <figcaption>
              <ImageIcon size={15} /> Sample fixture screenshot
            </figcaption>
            <img
              src={'/evidence/' + check.id + '.png'}
              alt={'Illustrative local storefront for ' + check.title}
            />
          </figure>
          <p className="notice">
            Simulated finding from the example storefront. Verification and confidence require a
            live inspection.
          </p>
        </>
      )}
    </div>
  )
}
export function WorkerDetails({
  role,
  record,
  view,
  open,
  loadEvidence,
}: {
  role: Role
  record: RecordEntry
  view: View
  open: (c: Check) => void
  loadEvidence?: (name: string) => Promise<Blob>
}) {
  // The crew's own browser views: what this agent last looked at while exploring.
  const latest = [...view.observed].reverse().find(
    (e) => (e as { screenshot?: string }).screenshot && (('role' in e ? e.role : undefined) ?? 'foreman') === role,
  ) as ({ screenshot: string; message: string } | undefined)
  const logs = view.observed.filter(
    (e) =>
      role === 'foreman' ||
      ('role' in e && e.role === role) ||
      ('check' in e && e.check.owner === role),
  )
  const findings = view.findings.filter((c) => role === 'foreman' || c.owner === role)
  return (
    <div className="details">
      <div className="worker-intro">
        <img src={portrait(role)} alt="" />
        <div>
          <span className="small-label">{crew[role].role}</span>
          <h3>{workerTask(role, view, record.job)}</h3>
        </div>
      </div>
      {latest && loadEvidence && (
        <figure>
          <figcaption>Latest view · {latest.message}</figcaption>
          <Artifact load={loadEvidence} name={latest.screenshot} />
        </figure>
      )}
      <h3>Recent actions</h3>
      {logs.length ? (
        <ul className="logs">
          {logs
            .slice(-8)
            .reverse()
            .map((e) => (
              <li key={e.seq}>
                <time>{clock(e.at)}</time>
                {e.message}
              </li>
            ))}
        </ul>
      ) : (
        <p>Waiting for an assignment.</p>
      )}
      <h3>Findings & evidence</h3>
      {findings.length ? (
        findings.map((c) => (
          <button className="list-button" key={c.id} onClick={() => open(c)}>
            {c.issue}
            <span className={'severity ' + c.severity?.toLowerCase()}>{c.severity}</span>
          </button>
        ))
      ) : (
        <p>No findings recorded for this crew member.</p>
      )}
    </div>
  )
}
export function Summary({
  record,
  view,
  onRun,
}: {
  record: RecordEntry
  view: View
  onRun: () => void
}) {
  const [copied, setCopied] = useState('')
  const report = reportMarkdown(record, view)
  function download() {
    const url = URL.createObjectURL(new Blob([report], { type: 'text/markdown;charset=utf-8' }))
    const a = document.createElement('a')
    a.href = url
    a.download = record.job.id + '-demo-report.md'
    a.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  }
  return (
    <div className="details">
      <div className="detail-tags">
        <span className="demo-tag">Demo mode</span>
        <span className="mono">{record.job.id}</span>
      </div>
      <h3>{record.job.name}</h3>
      <p className="mono wrap">{record.job.url}</p>
      <p>{record.job.description}</p>
      <h3>Test objectives</h3>
      <p>{record.job.goals}</p>
      <h3>{view.terminal ? 'Final verdict' : 'Current status'}</h3>
      <p className="result-title">{view.terminal ? view.verdict : view.status}</p>
      <p>
        {view.results.length} of {view.total} checks executed · {view.passed} passed ·{' '}
        {view.results.length - view.passed} failed · {view.total - view.results.length} unexecuted
      </p>
      <ul className="logs">
        {view.results.map((e) => (
          <li key={e.seq}>
            <span className={e.passed ? 'good' : 'bad'}>{e.passed ? 'PASS' : 'FAIL'}</span>
            {e.check.title}
          </li>
        ))}
      </ul>
      {!!view.findings.length && (
        <>
          <h3>Recommended follow-up</h3>
          <ul>
            {view.findings.map((c) => (
              <li key={c.id}>
                {c.issue} — verify that {c.expected.charAt(0).toLowerCase() + c.expected.slice(1)}
              </li>
            ))}
          </ul>
        </>
      )}
      {view.terminal && (
        <div className="action-row">
          <button className="secondary" onClick={download}>
            <Download size={15} />
            Export Markdown
          </button>
          <button
            className="secondary"
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(report)
                setCopied('Report copied.')
              } catch {
                setCopied('Clipboard unavailable. Use Export Markdown.')
              }
            }}
          >
            <Copy size={15} />
            Copy
          </button>
          <button className="secondary" onClick={onRun}>
            <RotateCcw size={15} />
            Rerun
          </button>
        </div>
      )}
      <p role="status">{copied}</p>
    </div>
  )
}
