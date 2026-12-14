import { useEffect, useState } from 'react'
import { ClipboardList, Flag, FlaskConical, Menu, Plus, Timer, Wrench, X } from 'lucide-react'
import { footPages, Nav, pages, StationPages, type Page } from './station/Pages'
import { CrewRoster } from './ui/CrewRoster'
import { EmptyState } from './ui/EmptyState'
import { Setup } from './station/Setup'
import {
  desktop,
  readProfile,
  writeProfile,
  theme,
  type Profile,
  type Project,
} from './station/profile'
import type { Job } from './inspection/model'
import { crew, type Check, type Role } from './inspection/model'
import { current, useSession } from './inspection/store'
import { inspect } from './ui/context'
import { Dialog } from './ui/Dialog'
import { JobForm } from './ui/JobForm'
import { Evidence, Summary, WorkerDetails } from './ui/Details'
import Garage from './garage/Garage'
import { Workspace } from './ui/Workspace'
import { portrait } from './ui/art'

type Screen = Page | 'welcome'
type Modal =
  | { type: 'new' | 'rerun' | 'report' | 'cancel' | 'connect' }
  | { type: 'worker'; role: Role }
  | { type: 'finding'; check: Check }
  | null
function screenFromHash(): Screen {
  const hash = location.hash.slice(1)
  if (hash === 'welcome' || (desktop && !readProfile().onboarded)) return 'welcome'
  return pages.find(([id]) => id === hash)?.[0] ?? 'garage'
}
export default function App() {
  const session = useSession()
  const record = current(session)
  const view = inspect(record)
  const [screen, setScreen] = useState<Screen>(screenFromHash)
  const [modal, setModal] = useState<Modal>(null)
  const [profile, setProfile] = useState(readProfile)
  const [rail, setRail] = useState(false)
  const [tour, setTour] = useState(-1)
  const [offer, setOffer] = useState(() => localStorage.getItem('pitstop.tour-offer') === '1')
  function closeOffer(start: boolean) {
    localStorage.removeItem('pitstop.tour-offer')
    setOffer(false)
    if (start) setTour(0)
  }
  const [intakeError, setIntakeError] = useState('')
  const [draft, setDraft] = useState<Job>()
  const empty = profile.intent === 'project' && screen === 'garage'
  function update(change: Partial<Profile>) {
    const next = { ...readProfile(), ...change }
    localStorage.setItem('pitstop.low-resource', String(next.quiet))
    writeProfile(next)
    setProfile(next)
  }
  function intake(project?: Project) {
    const latest = readProfile()
    if (desktop)
      void desktop
        .intake({
          project: project ?? latest.projects.find((p) => p.id === latest.selected),
          folder: latest.folder || undefined,
          roles: latest.roles,
          theme: theme(),
          quiet: latest.quiet,
          chief: latest.chief,
          detail: latest.detail,
        })
        .catch(() =>
          setIntakeError(
            'Could not switch sites. Finish or cancel the active local ticket, then retry.',
          ),
        )
    else setModal({ type: 'connect' })
  }
  function nav(to: Screen) {
    setRail(false)
    location.hash = to
    setScreen(to)
    setModal(null)
  }
  useEffect(() => {
    const handler = () => {
      setScreen(screenFromHash())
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
  if (screen === 'welcome')
    return (
      <Setup
        profile={profile}
        update={update}
        finish={() => {
          localStorage.setItem('pitstop.tour-offer', '1')
          setOffer(true)
          update({ onboarded: true, step: 0 })
          nav(profile.intent === 'project' ? 'projects' : 'garage')
        }}
      />
    )
  return (
    <div
      data-tour={screen === 'garage' ? tour : -1}
      className={
        'station ' +
        (rail ? 'rail-open ' : '') +
        (profile.detail === 'simple' ? 'simple-detail' : '')
      }
    >
      <header className="station-top">
        <button
          className="icon-btn nav-trigger"
          aria-label="Toggle navigation"
          onClick={() => setRail(!rail)}
        >
          <Menu size={18} />
        </button>
        <button className="brand" aria-label="PitStop QA home" onClick={() => nav('welcome')}>
          <span className="brand-mark" aria-hidden="true">
            <Flag size={15} strokeWidth={2.4} />
          </span>
          PitStop <span>QA</span>
        </button>
        <span className="version-chip">v0.3 · local</span>
        <span className="top-spacer" />
        <span className={'sample-badge' + (empty ? ' live' : '')}>
          <FlaskConical size={13} />
          {empty ? 'Local workspace' : 'Recorded sample'}
        </span>
        <button className="secondary local-intake" onClick={() => intake()}>
          Service intake
        </button>
        <button
          className="primary"
          onClick={() => {
            if (empty) {
              intake()
              return
            }
            setDraft(undefined)
            setModal({ type: 'new' })
          }}
        >
          <Plus size={15} />
          New service
        </button>
      </header>
      {intakeError && (
        <div role="alert" className="notice">
          {intakeError} <button onClick={() => setIntakeError('')}>Dismiss</button>
        </div>
      )}
      <div className="station-body">
        <aside className="station-rail">
          <div className="rail-workspace">
            <img src={portrait('foreman')} alt="" />
            <div>
              <b>{profile.name || 'My workshop'}</b>
              <small>Local workshop · {profile.chief}</small>
            </div>
          </div>
          <Nav page={screen} go={nav} />
          <section className="rail-crew" aria-label="Crew on the floor">
            <header>
              <span>Crew on the floor</span>
              <button onClick={() => nav('crew')}>Manage</button>
            </header>
            <CrewRoster
              record={record}
              view={view}
              chief={profile.chief}
              open={(role) => {
                if (screen !== 'garage') nav('garage')
                setModal({ type: 'worker', role })
              }}
            />
          </section>
          <Nav page={screen} go={nav} only={footPages} label="Workshop settings" />
        </aside>
        <main className={'station-page ' + (screen === 'garage' ? 'floor-page' : '')}>
          {empty ? (
            <>
              <div className="ticket-heading">
                <h1>Ready for service</h1>
                <button className="primary" onClick={() => intake()}>
                  Bring a car
                </button>
              </div>
              <section className="panel empty-bay">
                <Garage idle onSelect={() => nav('crew')} />
              </section>
              <div className="paper record-line">
                <div>
                  <strong>No active service ticket</strong>
                  <small>Select a project to prepare a real inspection.</small>
                </div>
                <button className="secondary" onClick={() => nav('projects')}>
                  Projects
                </button>
                <button className="secondary" onClick={() => update({ intent: 'sample' })}>
                  Explore recorded sample
                </button>
              </div>
            </>
          ) : screen === 'garage' ? (
            <>
              <div className="ticket-heading">
                <h1>
                  Service garage<span>.</span>
                </h1>
                <div className="ticket-meta">
                  <span className="chip technical">{record.job.id}</span>
                  <span
                    className={
                      'status-pill ' +
                      (view.terminal
                        ? view.verdict === 'Roadworthy'
                          ? ''
                          : view.verdict === 'Needs repair'
                            ? 'repair'
                            : 'stopped'
                        : session.playing || record.live
                          ? ''
                          : 'paused')
                    }
                  >
                    {view.terminal ? view.verdict : session.playing || record.live ? 'In service' : 'Paused replay'}
                  </span>
                  <button className="secondary" onClick={() => setModal({ type: 'report' })}>
                    <ClipboardList size={15} />
                    {new URL(record.job.url).host}
                  </button>
                </div>
              </div>
              {offer && tour < 0 && (
                <aside className="welcome-card" aria-label="Workshop tour">
                  <ol className="welcome-dots" aria-hidden="true">
                    {[0, 1, 2, 3, 4].map((i) => (
                      <li key={i} className={i === 0 ? 'on' : ''} />
                    ))}
                  </ol>
                  <img src={portrait('foreman')} alt="" />
                  <h2>Welcome to {profile.name || 'your workshop'}</h2>
                  <p>
                    {profile.chief} and the crew have parked a recorded storefront in the bay. Take a
                    short tour: the Chief, the car's ticket, a mechanic and the evidence behind a finding.
                  </p>
                  <div className="action-row">
                    <button className="primary" onClick={() => closeOffer(true)}>
                      Start the tour
                    </button>
                    <button className="ghost" onClick={() => closeOffer(false)}>
                      Skip for now
                    </button>
                  </div>
                </aside>
              )}
              {tour >= 0 && (
                <div className="tour-note" role="status">
                  <b>Workshop tour {tour + 1}/5</b>
                  <span>
                    {
                      [
                        'Select Crew Chief to see assignments.',
                        'Select the car to inspect this service ticket.',
                        'Select a mechanic to review its recorded activity.',
                        'Open a finding for its expected result and evidence.',
                        'Open Reports to review the verdict and start a corrected retest.',
                      ][tour]
                    }
                  </span>
                  <button onClick={() => setTour(tour < 4 ? tour + 1 : -1)}>
                    {tour < 4 ? 'Next' : 'Finish'}
                  </button>
                  <button aria-label="Skip tour" onClick={() => setTour(-1)}>
                    <X size={16} />
                  </button>
                </div>
              )}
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
          ) : (
            <StationPages
              key={screen}
              page={screen}
              profile={profile}
              update={update}
              records={session.records}
              record={record}
              intake={intake}
              open={(r) => {
                update({ intent: 'sample' })
                session.select(r.job.id)
                nav('garage')
              }}
              finding={(check) => setModal({ type: 'finding', check })}
              draft={(job) => {
                setDraft(job)
                setModal({ type: 'new' })
              }}
              setup={() => {
                update({ step: 0 })
                nav('welcome')
              }}
              tour={() => {
                update({ intent: 'sample' })
                setTour(0)
                nav('garage')
              }}
            />
          )}
        </main>
      </div>
      {modal && (
        <Dialog
          docked={modal.type === 'worker' || modal.type === 'finding' || modal.type === 'report'}
          title={modal.type === 'connect' ? 'Connect a local site' : title}
          close={() => setModal(null)}
        >
          {modal.type === 'connect' && (
            <div className="details">
              <EmptyState art="disconnected" title="No local runner in this browser">
                Open PitStop QA on Windows and choose Service intake to pair a local website. The
                standalone browser playground runs recorded samples.
              </EmptyState>
            </div>
          )}
          {(modal.type === 'new' || modal.type === 'rerun') && (
            <JobForm
              initial={modal.type === 'rerun' ? record.job : draft}
              defaults={profile.roles}
              submit={(draft) => {
                update({ intent: 'sample' })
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
    </div>
  )
}
