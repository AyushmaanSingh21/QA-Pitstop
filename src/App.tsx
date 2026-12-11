import { useEffect, useState } from 'react'
import {
  Archive,
  ChevronRight,
  ClipboardList,
  FlaskConical,
  Flag,
  History,
  LayoutDashboard,
  Link2,
  Plus,
  Timer,
  Warehouse,
  Wrench,
} from 'lucide-react'
import { crew, type Check, type Role } from './inspection/model'
import { current, useSession } from './inspection/store'
import { inspect } from './ui/context'
import { Dialog } from './ui/Dialog'
import { JobForm } from './ui/JobForm'
import { Evidence, Summary, WorkerDetails } from './ui/Details'
import { Workspace } from './ui/Workspace'

type Screen = 'garage' | 'history' | 'welcome'
type Modal =
  | { type: 'new' | 'rerun' | 'report' | 'cancel' }
  | { type: 'worker'; role: Role }
  | { type: 'finding'; check: Check }
  | null
function screenFromHash(): Screen {
  return location.hash === '#history'
    ? 'history'
    : location.hash === '#welcome'
      ? 'welcome'
      : 'garage'
}
function Flagmark() {
  return (
    <span className="flagmark" aria-hidden="true">
      <i />
      <i />
      <i />
      <i />
      <i />
      <i />
    </span>
  )
}

export default function App() {
  const session = useSession()
  const record = current(session)
  const view = inspect(record)
  const [screen, setScreen] = useState<Screen>(screenFromHash)
  const [modal, setModal] = useState<Modal>(null)
  function nav(to: Screen) {
    location.hash = to
    setScreen(to)
    setModal(null)
  }
  useEffect(() => {
    const handler = () => {
      setScreen(screenFromHash())
      setModal(null)
    }
    window.addEventListener('hashchange', handler)
    return () => window.removeEventListener('hashchange', handler)
  }, [])
  useEffect(() => {
    if (!session.playing) return
    let last = performance.now()
    const timer = window.setInterval(() => {
      const now = performance.now()
      session.advance((now - last) / 1000)
      last = now
    }, 250)
    return () => window.clearInterval(timer)
  }, [session.playing, session.advance])
  const title =
    modal?.type === 'new'
      ? 'New service job'
      : modal?.type === 'rerun'
        ? 'Rerun service job'
        : modal?.type === 'worker'
          ? crew[modal.role].name
          : modal?.type === 'finding'
            ? modal.check.issue!
            : modal?.type === 'cancel'
              ? 'Cancel this service?'
              : view.terminal
                ? 'Service report'
                : 'Job summary'
  return (
    <>
      <header className="topbar">
        <div className="top-inner">
          <button className="brand" aria-label="PitStop QA home" onClick={() => nav('welcome')}>
            <Flagmark />
            <span>
              PITSTOP<span className="accent"> QA</span>
            </span>
          </button>
          <nav aria-label="Workspace navigation">
            {location.protocol === 'pitstop:' && (
              <button onClick={() => (window as Window & { pitstopDesktop?: { intake: () => Promise<void> } }).pitstopDesktop?.intake()}>
                Service intake
              </button>
            )}
            <button className={screen === 'garage' ? 'selected' : ''} onClick={() => nav('garage')}>
              <Warehouse size={16} />
              Garage
            </button>
            <button
              className={screen === 'history' ? 'selected' : ''}
              onClick={() => nav('history')}
            >
              <History size={16} />
              Job history
            </button>
          </nav>
          <button className="primary new-job" onClick={() => setModal({ type: 'new' })}>
            <Plus size={16} />
            New service
          </button>
        </div>
      </header>
      <main>
        {screen === 'garage' && (
          <>
            <div className="page-title">
              <div>
                <div className="eyebrow">
                  <span className="stripes" /> SERVICE STATION
                </div>
                <h1>
                  Service garage<span className="title-dot">.</span>
                </h1>
                <div className="job-meta">
                  <button onClick={() => setModal({ type: 'report' })}>
                    <ClipboardList size={14} />
                    {record.job.id}
                  </button>
                  <i />
                  <span>
                    <Link2 size={14} />
                    {new URL(record.job.url).host}
                  </span>
                </div>
              </div>
              <div className="session-state">
                <span className="demo-tag">
                  <FlaskConical size={13} />
                  Demo mode
                </span>
                <span className="state-tag">
                  <span className={'dot ' + (record.cancelled ? 'red' : 'green')} />
                  {view.status}
                </span>
              </div>
            </div>
            <Workspace
              r={record}
              v={view}
              pick={(actor) =>
                setModal(actor === 'car' ? { type: 'report' } : { type: 'worker', role: actor })
              }
              finding={(check) => setModal({ type: 'finding', check })}
              report={() => setModal({ type: 'report' })}
              rerun={() => setModal({ type: 'rerun' })}
              cancel={() => setModal({ type: 'cancel' })}
            />
          </>
        )}
        {screen === 'history' && (
          <>
            <div className="page-title">
              <div>
                <div className="eyebrow">
                  <Archive size={15} />
                  SERVICE RECORDS
                </div>
                <h1>
                  Job history<span className="title-dot">.</span>
                </h1>
                <p>Service jobs saved on this device.</p>
              </div>
            </div>
            <section className="panel history">
              <header className="panel-head">
                <div>
                  <ClipboardList size={17} />
                  <h2>Service jobs</h2>
                </div>
                <span className="counter">{session.records.length}</span>
              </header>
              {session.records.map((r) => (
                <button
                  key={r.job.id}
                  className="history-row"
                  onClick={() => {
                    session.select(r.job.id)
                    nav('garage')
                  }}
                >
                  <span className="mono">{r.job.id}</span>
                  <div>
                    <strong>{r.job.name}</strong>
                    <small>
                      {new URL(r.job.url).host} · {new Date(r.job.created).toLocaleDateString()}
                    </small>
                  </div>
                  <span>{inspect(r).status}</span>
                  <ChevronRight size={16} />
                </button>
              ))}
            </section>
          </>
        )}
        {screen === 'welcome' && (
          <section className="welcome">
            <div className="welcome-copy">
              <div className="eyebrow">
                <Flag size={16} />
                PITSTOP QA
              </div>
              <h1>
                Give your website a pit stop before you ship<span className="title-dot">.</span>
              </h1>
              <p>
                Watch Wrench, Polish and Scout inspect a sample storefront, then follow each finding
                back to its evidence.
              </p>
              <div className="action-row">
                <button className="primary" onClick={() => nav('garage')}>
                  <LayoutDashboard size={16} />
                  Enter garage
                </button>
                <button className="secondary" onClick={() => setModal({ type: 'new' })}>
                  <Plus size={16} />
                  New service
                </button>
              </div>
            </div>
            <div
              className="welcome-art"
              role="img"
              aria-label="Teal rally car parked inside the pixel-art garage"
            >
              <img src="/art/car.png" alt="" />
            </div>
          </section>
        )}
      </main>
      {modal && (
        <Dialog docked={modal.type === 'worker' || modal.type === 'finding' || modal.type === 'report'} title={title} close={() => setModal(null)}>
          {(modal.type === 'new' || modal.type === 'rerun') && (
            <JobForm
              initial={modal.type === 'rerun' ? record.job : undefined}
              submit={(draft) => {
                session.start(draft)
                nav('garage')
              }}
            />
          )}
          {modal.type === 'worker' && (
            <WorkerDetails
              record={record}
              view={view}
              role={modal.role}
              open={(check) => setModal({ type: 'finding', check })}
            />
          )}
          {modal.type === 'finding' && <Evidence check={modal.check} />}
          {modal.type === 'report' && (
            <Summary record={record} view={view} onRun={() => setModal({ type: 'rerun' })} />
          )}
          {modal.type === 'cancel' && (
            <div className="details">
              <p>
                Completed checks and their evidence will stay in job history. The report will be
                marked incomplete.
              </p>
              <div className="action-row">
                <button className="secondary" onClick={() => setModal(null)}>
                  <Timer size={15} />
                  Keep running
                </button>
                <button
                  className="primary"
                  onClick={() => {
                    session.cancel()
                    setModal(null)
                  }}
                >
                  <Wrench size={15} />
                  Cancel service
                </button>
              </div>
            </div>
          )}
        </Dialog>
      )}
    </>
  )
}
