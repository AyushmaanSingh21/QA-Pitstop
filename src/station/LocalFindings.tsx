import { useEffect, useState } from 'react'
import { type localClient, type Row, type LiveReport } from '../inspection/local'
import type { Check } from '../inspection/model'

type Issue = {
  fingerprint: string
  check_id: string
  status: string
  last_verified: string
  verified_in_latest_run: boolean
  oracle_drift: string | null
  revision: string | null
}
export function LocalFindings({
  rows,
  client,
  open,
}: {
  rows: Row[]
  client: ReturnType<typeof localClient>
  open: (id: string, check: Check) => void
}) {
  const [id, select] = useState('')
  const ticket = rows.find((r) => r.id === id) ?? rows[0]
  const [data, setData] = useState<{ report: LiveReport; issues: Issue[] }>()
  const [error, setError] = useState('')
  const [search, query] = useState('')
  const [severity, filter] = useState('')
  const [result, classify] = useState('')
  useEffect(() => {
    let active = true
    setData(undefined)
    setError('')
    if (ticket)
      Promise.all([
        client.json<LiveReport>('jobs/' + ticket.id + '/report'),
        client.json<Issue[]>('jobs/' + ticket.id + '/issues'),
      ])
        .then(([report, issues]) => {
          if (active) setData({ report, issues })
        })
        .catch(() => {
          if (active)
            setError('Could not read the recorded findings. Reopen this register to retry.')
        })
    return () => {
      active = false
    }
  }, [client, ticket])
  const matches = (data?.report.checks ?? []).filter(
    (c) =>
      ['failed', 'blocked', 'inconclusive'].includes(c.result ?? '') &&
      (!severity || severity === c.severity) &&
      (!result || result === c.result) &&
      (c.title + ' ' + c.actual + ' ' + c.path).toLowerCase().includes(search.toLowerCase()),
  )
  return (
    <>
      <header className="catalog-head">
        <div>
          <h1>Findings register</h1>
          <p>Recorded outcomes and independent verification for a local ticket.</p>
        </div>
      </header>
      {!ticket ? (
        <p>No recorded tickets yet.</p>
      ) : (
        <>
          <label className="ticket-select">
            Project and run
            <select value={ticket.id} onChange={(e) => select(e.target.value)}>
              {rows.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.suite.name} · {new Date(r.started * 1000).toLocaleString()}
                </option>
              ))}
            </select>
          </label>
          <div className="filter-line">
            <label className="searchbar">
              <input
                aria-label="Search local findings"
                placeholder="Search observation or path"
                value={search}
                onChange={(e) => query(e.target.value)}
              />
            </label>
            <select
              aria-label="Finding severity"
              value={severity}
              onChange={(e) => filter(e.target.value)}
            >
              <option value="">All severities</option>
              {['High', 'Medium', 'Low'].map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
            <select
              aria-label="Classification"
              value={result}
              onChange={(e) => classify(e.target.value)}
            >
              <option value="">All classifications</option>
              <option value="failed">Confirmed defect</option>
              <option value="blocked">Blocked</option>
              <option value="inconclusive">Inconclusive</option>
            </select>
          </div>
          {error ? (
            <p role="alert">{error}</p>
          ) : !data ? (
            <p role="status">Loading observations…</p>
          ) : (
            <>
              <div className="paper">
                {matches.map((c) => (
                  <button className="record-line" key={c.id} onClick={() => open(ticket.id, c)}>
                    <b className={'severity ' + c.severity?.toLowerCase()}>{c.severity}</b>
                    <div>
                      <strong>{c.title}</strong>
                      <small>{c.actual}</small>
                    </div>
                    <code>
                      {c.verification} · {c.result}
                    </code>
                  </button>
                ))}
                {!matches.length && (
                  <p className="record-line">No matching observations in this run.</p>
                )}
              </div>
              {!!data.issues.length && (
                <>
                  <h2>Issue history through this run</h2>
                  <div className="paper">
                    {data.issues.map((i) => (
                      <div className="record-line" key={i.fingerprint}>
                        <div>
                          <strong>
                            {i.check_id} · {i.status}
                          </strong>
                          <small>
                            Last verified in {i.last_verified}
                            {i.revision ? ' · ' + i.revision : ''}
                          </small>
                        </div>
                        <span>
                          {i.oracle_drift
                            ? 'Changed expectation'
                            : i.verified_in_latest_run
                              ? 'Verified in this run'
                              : 'Historical observation'}
                        </span>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </>
          )}
        </>
      )}
    </>
  )
}
