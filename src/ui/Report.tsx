import { useState } from 'react'
import { Copy, Download } from 'lucide-react'
import { crew, type Check, type Specialist } from '../inspection/model'
import {
  coverageLines,
  exportFixPrompt,
  exportReport,
  exportSuite,
  groupChecks,
  type LiveReport,
} from '../inspection/local'

const tone: Record<string, string> = { 'Ready to ship': 'ready', 'Not yet': 'not-yet', "Couldn't tell": 'unknown' }

function owner(role: string) {
  return role in crew ? crew[role as Specialist].name : role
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
      {explain && <p className="crew-explain"><b>Crew Chief:</b> {explain}</p>}
      {!!check.details?.length && <ul className="where">{check.details.slice(0, 8).map(d => <li key={d}>{d}</li>)}</ul>}
      {check.why && <p><b>Why it matters</b> {check.why}</p>}
      {check.fix && <p><b>How to fix</b> {check.fix}</p>}
      <p className="finding-foot">
        <span>{check.surface === 'project' ? 'Found in your code' : check.path}{check.proposed_by ? ' · proposed by ' + owner(check.proposed_by) : ''}</span>
        {check.surface !== 'project' && <button className="secondary" onClick={() => open(check)}>Open evidence</button>}
      </p>
    </details>
  )
}

export function ReportView({
  report,
  terminal,
  open,
  reproduce,
}: {
  report: LiveReport
  terminal: boolean
  open: (check: Check) => void
  reproduce: (oracleId: string) => void
}) {
  const [copied, setCopied] = useState('')
  const groups = groupChecks(report.checks)
  const explain = new Map(report.summary?.explanations.map(e => [e.check_id, e.explanation]))
  const readiness = report.readiness
  const list = (title: string, checks: Check[], hint: string) => !!checks.length && (
    <section className="report-group">
      <h3>{title} <span className="count">{checks.length}</span></h3>
      <p className="hint">{hint}</p>
      {checks.map(c => <Finding key={c.id} check={c} explain={explain.get(c.id)} open={open} />)}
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
  return (
    <div className="details report">
      <h3>{report.suite.name}</h3>
      <p className="mono wrap">{report.scope}</p>
      <p>{report.goal}</p>
      {!terminal ? (
        <p role="status">Inspection in progress. The report fills in as checks finish.</p>
      ) : readiness ? (
        <div className={'readiness ' + (tone[readiness.label] ?? 'unknown')} role="status">
          <span className="small-label">Ready to deploy?</span>
          <strong>{readiness.label}</strong>
          <p>{readiness.reason}</p>
          <small>Engine verdict: {report.verdict}</small>
        </div>
      ) : (
        <h3>{report.verdict}</h3>
      )}
      <p className="report-counts">
        {Object.entries(report.counts).filter(([, v]) => v).map(([k, v]) => v + ' ' + k.replace('_', ' ')).join(' · ')}
      </p>
      {report.summary && (
        <section className="crew-summary">
          <span className="small-label">AI summary · {report.summary.written_by}</span>
          <p>{report.summary.headline}</p>
          <small>Explains the results in plain words. It never changes a result; the engine decides those.</small>
        </section>
      )}
      {list('Fix these', groups.fix, 'Failed checks, most serious first. "Confirmed twice" means a fresh browser saw it again; "Found in code" comes from reading your project.')}
      {list('Probably broken', groups.seenOnce, 'Failed once but could not be replayed safely. Check these by hand.')}
      {list('Needs your review', groups.review, 'PitStop found something it cannot judge alone, such as raw HTML that may or may not hold user input.')}
      {list("Couldn't test", groups.untested, 'A page, permission or resource was unavailable, so these were not settled.')}
      {!!groups.passed.length && (
        <details className="report-group">
          <summary>Passed <span className="count">{groups.passed.length}</span></summary>
          <ul className="logs">{groups.passed.map(c => <li key={c.id}><span className="good">PASS</span>{c.title}: {c.actual}</li>)}</ul>
        </details>
      )}
      {!!groups.notApplicable.length && (
        <details className="report-group">
          <summary>Not applicable <span className="count">{groups.notApplicable.length}</span></summary>
          <ul>{groups.notApplicable.map(c => <li key={c.id}>{c.title}: {c.actual}</li>)}</ul>
        </details>
      )}
      {!!(report.notes?.length || report.questions?.length) && (
        <section className="report-group">
          <h3>From the crew</h3>
          {!!report.questions?.length && <><p className="hint">Questions for you. Answers make the next run sharper.</p>
            <ul>{report.questions.map(q => <li key={q.question}><b>{owner(q.role)}:</b> {q.question}</li>)}</ul></>}
          {!!report.notes?.length && <ul>{report.notes.map((n, i) => (
            <li key={i}><b>{owner(n.role)}:</b> {n.title}. {n.detail}{n.where ? ' (' + n.where + ')' : ''}</li>))}</ul>}
        </section>
      )}
      {!!report.manual?.length && (
        <details className="report-group">
          <summary>Before you deploy, also check <span className="count">{report.manual.length}</span></summary>
          <p className="hint">PitStop can't see these from localhost.</p>
          <ul className="manual">{report.manual.map(m => <li key={m.title}><b>{m.title}:</b> {m.detail}</li>)}</ul>
        </details>
      )}
      {report.discovery?.page_graph && (
        <details className="report-group">
          <summary>Route coverage</summary>
          <ul>{coverageLines(report.discovery.page_graph).map(line => <li key={line}>{line}</li>)}</ul>
        </details>
      )}
      {terminal && report.fix_prompt && (
        <section className="fix-prompt">
          <h3>Prompt for your AI coding assistant</h3>
          <p className="hint">Paste this into the tool that built your app. It lists every problem with evidence and the fix. Secret values are redacted.</p>
          <textarea readOnly aria-label="Fix prompt" value={report.fix_prompt} rows={10} />
          <div className="action-row">
            <button className="primary" onClick={copyPrompt}><Copy size={15} />Copy prompt</button>
            <button className="secondary" onClick={() => exportFixPrompt(report)}><Download size={15} />Download prompt</button>
          </div>
          <p role="status">{copied}</p>
        </section>
      )}
      {terminal && (
        <div className="action-row">
          <button className="secondary" onClick={() => exportReport(report)}><Download size={15} />Export Markdown</button>
          <button className="secondary" onClick={() => exportSuite(report)}><Download size={15} />Export replay suite</button>
          {[...(report.suite.oracles ?? []), ...(report.suite.proposed ?? [])].map(o => (
            <button key={o.id} className="secondary" onClick={() => reproduce(o.id)}>
              <Download size={15} />Export reproduction: {o.title}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
