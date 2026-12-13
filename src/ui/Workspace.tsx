import { useState, type CSSProperties } from 'react'
import {
  Activity,
  AudioLines,
  ChevronRight,
  CircleAlert,
  CircleCheck,
  Clock3,
  Flag,
  Focus,
  Gauge,
  ListChecks,
  Maximize2,
  Minimize2,
  MousePointer2,
  Pause,
  Play,
  RotateCcw,
  Square,
  Users,
  Warehouse,
} from 'lucide-react'
import { CrewBoard } from './CrewBoard'
import Garage, { type Selection } from '../garage/Garage'
import { clock, crew, specialists, type Check } from '../inspection/model'
import { useSession, type RecordEntry } from '../inspection/store'
import { workerTask, type View } from './context'
import { portrait } from './art'
type Props = {
  r: RecordEntry
  v: View
  pick: (actor: Selection) => void
  finding: (check: Check) => void
  report: () => void
  rerun: () => void
  cancel: () => void
}

export function Workspace({ r, v, pick, finding, report, rerun, cancel }: Props) {
  const [tab, setTab] = useState<'findings' | 'activity'>('findings')
  const [mode, setMode] = useState<'floor' | 'board'>('floor')
  const [compactCrew, setCompactCrew] = useState(false)
  const [dockWidth, setDockWidth] = useState(300)
  const [hideFeed, setHideFeed] = useState(false)
  const [expanded, setExpanded] = useState(false)
  const { playing, speed, toggle, tempo } = useSession()
  const findings = [...v.findings].sort(
    (a, b) =>
      ['High', 'Medium', 'Low'].indexOf(a.severity!) -
      ['High', 'Medium', 'Low'].indexOf(b.severity!),
  )
  function inspectActor(actor: Selection) {
    setExpanded(false)
    setHideFeed(false)
    pick(actor)
  }
  function inspectFinding(check: Check) {
    setExpanded(false)
    setHideFeed(false)
    finding(check)
  }
  return (
    <div
      className={
        'workshop-shell' + (compactCrew ? ' compact-crew' : '') + (hideFeed ? ' feed-closed' : '')
      }
      style={{ '--dock-width': dockWidth + 'px' } as CSSProperties}
    >
      <div className="workspace-grid">
        <section
          className={'panel garage-panel' + (expanded ? ' expanded' : '')}
          onKeyDown={(e) => {
            if (e.key === 'Escape') setExpanded(false)
          }}
        >
          <header className="panel-head bay-head">
            <div>
              <Warehouse size={18} />
              <h2>{mode === 'floor' ? 'Garage floor' : 'Crew tasks'}</h2>
            </div>
            <button
              className="feed-toggle"
              aria-expanded={!hideFeed}
              onClick={() => setHideFeed(!hideFeed)}
            >
              {hideFeed ? 'Show inspector' : 'Hide inspector'}
            </button>
            <div className="workbench-switch" role="group" aria-label="Workspace view">
              <button aria-pressed={mode === 'floor'} onClick={() => setMode('floor')}>
                Floor
              </button>
              <button aria-pressed={mode === 'board'} onClick={() => setMode('board')}>
                Crew tasks
              </button>
            </div>
            <button
              className="icon-btn"
              aria-label={expanded ? 'Restore garage size' : 'Expand garage'}
              aria-pressed={expanded}
              onClick={() => setExpanded(!expanded)}
            >
              {expanded ? <Minimize2 size={16} /> : <Maximize2 size={16} />}
            </button>
          </header>
          {mode === 'floor' ? (
            <Garage onSelect={inspectActor} record={r.live ? r : undefined} />
          ) : (
            <CrewBoard
              record={r}
              view={v}
              inspectCrew={inspectActor}
              openEvidence={inspectFinding}
            />
          )}
          <div className="transport">
            <div className="play-group">
              {(!r.live || v.terminal) && (
                <button className="player-button" onClick={v.terminal ? rerun : toggle}>
                  {v.terminal ? (
                    <RotateCcw size={14} />
                  ) : playing ? (
                    <Pause size={14} />
                  ) : (
                    <Play size={14} fill="currentColor" />
                  )}
                  {v.terminal ? 'Rerun' : playing ? 'Pause' : 'Resume'}
                </button>
              )}
              {!r.live && (
                <button
                  className="speed"
                  onClick={tempo}
                  aria-label={'Playback speed ' + speed + ' times'}
                >
                  {speed}×
                </button>
              )}
              <span className="transport-time">
                <Clock3 size={14} />
                {clock(r.elapsed)}
              </span>
            </div>
            <span className="scene-hint">
              <MousePointer2 size={13} />
              {mode === 'floor'
                ? 'Select a crew member or car'
                : 'Select a check to inspect its result'}
            </span>
          </div>
        </section>
        <div
          className="dock-divider"
          role="separator"
          aria-label="Inspector width"
          aria-orientation="vertical"
          aria-valuemin={240}
          aria-valuemax={450}
          aria-valuenow={dockWidth}
          tabIndex={0}
          onKeyDown={(e) => {
            if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
              e.preventDefault()
              setDockWidth((w) =>
                Math.min(450, Math.max(240, w + (e.key === 'ArrowLeft' ? 16 : -16))),
              )
            }
          }}
          onPointerDown={(e) => e.currentTarget.setPointerCapture(e.pointerId)}
          onPointerMove={(e) => {
            if (e.currentTarget.hasPointerCapture(e.pointerId))
              setDockWidth(
                Math.min(
                  450,
                  Math.max(
                    240,
                    e.currentTarget.parentElement!.getBoundingClientRect().right - e.clientX,
                  ),
                ),
              )
          }}
        />
        <aside id="workshop-inspector" className="inspector">
          <section className="panel feed-panel">
            <header className="panel-head">
              <div>
                <Activity className="accent" size={18} />
                <h2>Live findings</h2>
              </div>
              <span className="counter">{String(findings.length).padStart(2, '0')}</span>
            </header>
            <div className="feed-tabs" role="group" aria-label="Inspection feed">
              <button aria-pressed={tab === 'findings'} onClick={() => setTab('findings')}>
                Findings
              </button>
              <button aria-pressed={tab === 'activity'} onClick={() => setTab('activity')}>
                Activity log
              </button>
            </div>
            <div className="feed-content">
              {tab === 'findings' ? (
                findings.length ? (
                  findings.map((c) => (
                    <button className="finding" key={c.id} onClick={() => finding(c)}>
                      <span className={'issue-icon ' + c.severity?.toLowerCase()}>
                        <CircleAlert size={16} />
                      </span>
                      <div>
                        <div className="finding-meta">
                          <span className={'severity ' + c.severity?.toLowerCase()}>
                            {c.severity}
                          </span>
                          <span>{crew[c.owner].name}</span>
                        </div>
                        <h3>{c.issue}</h3>
                        <span className="route">{c.path}</span>
                      </div>
                      <ChevronRight className="chevron" size={15} />
                    </button>
                  ))
                ) : (
                  <div className="empty-feed">
                    <CircleCheck size={22} />
                    No findings recorded.
                  </div>
                )
              ) : (
                <ul className="logs feed-log">
                  {v.observed
                    .slice()
                    .reverse()
                    .map((e) => (
                      <li key={e.seq}>
                        <time>{clock(e.at)}</time>
                        {e.message}
                      </li>
                    ))}
                </ul>
              )}
            </div>
          </section>
          <section className="panel progress-panel">
            <div className="progress-title">
              <div>
                <Gauge size={16} />
                <h2>Service progress</h2>
              </div>
              <strong>{v.percent}%</strong>
            </div>
            <progress value={v.percent} max="100" aria-label="Service progress" />
            <div className="progress-caption">
              <ListChecks size={14} />
              {v.results.length} of {v.total} checks complete
            </div>
            <ol className="stages" aria-label="Inspection stages">
              <li>
                <CircleCheck size={15} className="good" />
                Job intake complete
              </li>
              <li>
                {v.completed && !r.cancelled ? (
                  <CircleCheck size={15} className="good" />
                ) : (
                  <Activity size={15} className="accent" />
                )}
                Crew inspection
              </li>
              <li>
                <Flag size={15} className={v.terminal ? 'good' : ''} />
                {v.terminal ? 'Report available' : 'Prepare service report'}
              </li>
            </ol>
            <div className="phase">
              <span className={'dot ' + (r.cancelled ? 'red' : 'green')} />
              {v.terminal ? v.status : r.live || playing ? 'Running inspections' : 'Replay paused'}
              <button onClick={v.terminal ? report : cancel}>
                {v.terminal ? (
                  <>
                    <Flag size={12} />
                    View report
                  </>
                ) : (
                  <>
                    <Square size={10} />
                    Cancel
                  </>
                )}
              </button>
            </div>
          </section>
        </aside>
      </div>
      <section className="crew-section" onClick={() => setHideFeed(false)}>
        <div className="section-title">
          <div>
            <Users size={20} />
            <h2>Inspection crew</h2>
          </div>
          <button className="foreman-link" onClick={() => pick('foreman')}>
            <img src={portrait('foreman')} alt="" />
            Inspect Crew Chief
            <ChevronRight size={13} />
          </button>
        </div>
        <button
          className="crew-toggle"
          onClick={() => setCompactCrew(!compactCrew)}
          aria-expanded={!compactCrew}
          aria-label={compactCrew ? 'Expand crew sidebar' : 'Collapse crew sidebar'}
        >
          <Users size={16} />
          <span>{compactCrew ? 'Expand' : 'Collapse crew'}</span>
        </button>
        <div className="roster">
          {specialists.map((role) => (
            <button
              key={role}
              title={crew[role].name + ' · ' + crew[role].role}
              aria-label={
                crew[role].name + ' ' + crew[role].role + ' · ' + workerTask(role, v, r.job)
              }
              className={'crew-card ' + role}
              onClick={() => pick(role)}
            >
              <span className="portrait">
                <img src={portrait(role)} alt="" />
              </span>
              <div className="crew-copy">
                <div>
                  <h3>{crew[role].name}</h3>
                  <span className="crew-role">{crew[role].role}</span>
                </div>
                <p>
                  <span className={'dot ' + (r.job.roles.includes(role) ? 'green' : '')} />
                  {workerTask(role, v, r.job)}
                </p>
              </div>
              <ChevronRight size={16} />
            </button>
          ))}
        </div>
      </section>
      <footer className="workspace-foot">
        <span>
          <AudioLines size={14} /> {r.live ? 'Recorded browser events' : 'Recorded sample'} ·{' '}
          {v.observed.at(-1)?.message ?? 'Awaiting first event'}
        </span>
        <span>
          <Focus size={14} /> Local workspace
        </span>
      </footer>
    </div>
  )
}
