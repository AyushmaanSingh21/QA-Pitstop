import { Application, Assets, Container, Graphics, Rectangle, Sprite, Text, Texture } from 'pixi.js'
import 'pixi.js/unsafe-eval' // Use Pixi's static shader bindings under Electron's CSP.
import { crew, specialists, type InspectionEvent, type Role } from '../inspection/model'
import type { RecordEntry } from '../inspection/store'
import type { Selection } from './Garage'
import { playgrounds, walkRoute, type FloorMap, type Playground, type Point } from './floorMap'

type Run = RecordEntry & { playing: boolean; speed: number; events: InspectionEvent[] }
const roles: Role[] = [...specialists, 'foreman']
const root = '/art/floors/'
const SCALE = 3 // Painted rooms are ~3.4x the 480 x 288 world, so draw at 3x for crisp detail.
const CELL = 120 // Each mechanic strip holds eight 120 px frames.
const HEIGHT = 40 // Mechanic height in world pixels.
const FRAME = { front: 0, back: 1, left: 2, right: 3, walkLeft: 4, walkRight: 5, work: 6, alert: 7 }
const BUBBLE_SECONDS = 4.5
const clamp = (n: number) => Math.max(0, Math.min(1, n))
const ink = 0x1f1d1a
const paper = 0xfffdf7
const amber = 0xf2b43c

function along(path: Point[], fraction: number) {
  const distance = clamp(fraction) * (path.length - 1)
  const index = Math.min(Math.floor(distance), Math.max(0, path.length - 2))
  const a = path[index], b = path[index + 1] ?? a
  return { x: a.x + (b.x - a.x) * (distance - index), y: a.y + (b.y - a.y) * (distance - index), dx: b.x - a.x, dy: b.y - a.y }
}

function selectable(target: Container, action: () => void) {
  target.eventMode = 'static'
  target.cursor = 'pointer'
  target.on('pointertap', action)
}

function label(text: string, size: number, color = ink, weight: 'normal' | 'bold' = 'bold') {
  return new Text({
    text,
    resolution: SCALE * Math.max(1, devicePixelRatio),
    style: { fontFamily: '"IBM Plex Mono", ui-monospace, monospace', fontSize: size, fontWeight: weight, fill: color },
  })
}

/** Munder-style chat bubble: paper card, ink border, tail pointing at the speaker. */
function bubble() {
  const box = new Container()
  const frame = box.addChild(new Graphics())
  const text = box.addChild(label('', 6, ink, 'normal'))
  text.anchor.set(0.5, 1)
  let current = ''
  return {
    box,
    set(value: string) {
      if (value === current) return
      current = value
      text.text = value
      const w = text.width + 7, h = text.height + 3
      text.position.set(0, -4.5)
      frame.clear()
        .roundRect(-w / 2, -h - 3, w, h, 1.5).fill(paper).stroke({ color: ink, width: 0.7 })
        .poly([-2, -3.4, 2, -3.4, 0, -0.6]).fill(paper)
        .moveTo(-2, -3).lineTo(0, -0.6).lineTo(2, -3).stroke({ color: ink, width: 0.7 })
    },
  }
}

function shorten(message: string) {
  const text = message.replace(/\.$/, '')
  return text.length > 34 ? text.slice(0, 33) + '…' : text
}

/** What a crew member would say right now, from the recorded event stream. */
function speech(role: Role, events: InspectionEvent[], t: number) {
  for (let i = events.length - 1; i >= 0; i--) {
    const e = events[i]
    if (t - e.at > BUBBLE_SECONDS) break
    if (role === 'foreman' && (e.type === 'job.started' || e.type === 'plan.created' || e.type === 'job.completed'))
      return e.type === 'job.completed' ? 'Report filed.' : e.type === 'job.started' ? 'Bring it into the bay!' : shorten(e.message)
    if (role === 'foreman' || e.type === 'job.started' || e.type === 'job.completed' || e.type === 'plan.created') continue
    if (e.type === 'finding.created' && e.check.owner === role) return 'Found: ' + shorten(e.check.issue ?? e.check.title)
    if (e.type === 'check.completed' && e.check.owner === role) return shorten(e.message)
    if ((e.type === 'agent.working' || e.type === 'browser.action') && e.role === role) return shorten(e.message)
  }
  return ''
}

export async function createGarage(host: HTMLElement, theme: Playground, select: (id: Selection) => void, getRun: () => Run, signal: AbortSignal) {
  const config = playgrounds[theme]
  const response = await fetch(root + theme + '.tmj', { signal })
  if (!response.ok) throw Error('Unable to load playground map')
  const map: FloorMap = await response.json()
  const room = map.layers.find(layer => layer.type === 'imagelayer' && layer.visible)?.image
  if (!room) throw Error('Playground has no painted room')
  const absolute = (path: string) => new URL(path, document.baseURI).href
  const urls = [root + room, config.car, config.carOpen, config.carGlow, ...roles.map(id => '/art/v2/sprites/' + id + '.png')]
  Assets.setPreferences({ preferWorkers: false })
  const loaded = await Assets.load<Texture>(urls.map(absolute))
  if (signal.aborted) return
  const tex = (path: string) => loaded[absolute(path)]
  const anchors = new Map(map.layers.find(layer => layer.name === 'Anchors')?.objects?.map(o => [o.name, o]))
  const anchor = (name: string) => {
    const point = anchors.get(name)
    if (!point) throw Error('Missing floor anchor ' + name)
    return point
  }
  const routes = roles.map(role => role === 'foreman' ? [anchor('foreman.home')] : walkRoute(map, anchor(role + '.home'), anchor(role + '.work')))
  const entry = anchor('entry'), bay = anchor('car')
  const width = map.width * map.tilewidth, height = map.height * map.tileheight
  const app = new Application()
  await app.init({ width: width * SCALE, height: height * SCALE, preference: ['webgl', 'canvas'], antialias: true, autoStart: false, background: '#2a2622' })
  const frames: Texture[] = []
  function destroy() {
    app.destroy({ removeView: true }, { children: true })
    for (const texture of frames) texture.destroy(false)
  }
  if (signal.aborted) { destroy(); return }
  signal.addEventListener('abort', destroy, { once: true })
  try {
    app.stage.scale.set(SCALE)
    const backdrop = app.stage.addChild(new Sprite(tex(root + room)))
    backdrop.setSize(width, height)
    backdrop.eventMode = 'none'
    const depth = app.stage.addChild(new Container())
    depth.sortableChildren = true
    const overlay = app.stage.addChild(new Container())

    const car = depth.addChild(new Sprite(tex(config.car)))
    car.anchor.set(0.5)
    car.setSize(config.carWidth, config.carHeight)
    const carShadow = depth.addChild(new Graphics().roundRect(-config.carWidth / 2 + 3, -config.carHeight / 2 + 6, config.carWidth - 6, config.carHeight - 6, 10).fill({ color: 0x000000, alpha: 0.22 }))
    let carHover = false
    selectable(car, () => select('car'))
    car.on('pointerover', () => { carHover = true })
    car.on('pointerout', () => { carHover = false })

    const actors = roles.map((role, index) => {
      const strip = Array.from({ length: 8 }, (_, i) => new Texture({ source: tex('/art/v2/sprites/' + role + '.png').source, frame: new Rectangle(i * CELL, 0, CELL, CELL) }))
      frames.push(...strip)
      const actor = depth.addChild(new Container())
      actor.addChild(new Graphics().ellipse(0, 0, 8, 2.6).fill({ color: 0x000000, alpha: 0.3 }))
      const sprite = actor.addChild(new Sprite(strip[FRAME.front]))
      sprite.anchor.set(0.5, 0.97)
      sprite.scale.set(HEIGHT / (CELL * 0.88))
      selectable(actor, () => select(role))
      actor.hitArea = new Rectangle(-10, -HEIGHT, 20, HEIGHT + 3)
      // Name tag under the feet, Munder-style: name on top, live status beneath.
      const tag = overlay.addChild(new Container())
      const name = label(role === 'foreman' ? 'Chief' : crew[role].name, 6, paper)
      name.anchor.set(0.5, 0)
      const state = label('idle', 5, 0xf2b43c, 'normal')
      state.anchor.set(0.5, 0)
      state.y = name.height - 0.6
      const w = Math.max(name.width, 22) + 6
      const plate = new Graphics().roundRect(-w / 2, -1, w, name.height + state.height + 1, 2).fill({ color: ink, alpha: 0.86 })
      tag.addChild(plate, name, state)
      selectable(tag, () => select(role))
      const talk = bubble()
      overlay.addChild(talk.box)
      const alert = overlay.addChild(label('!', 10, amber))
      alert.anchor.set(0.5, 1)
      return { role, path: routes[index], actor, sprite, strip, tag, state, talk, alert }
    })

    let sample = -1, sampledAt = 0, jobId = ''
    const motion = matchMedia('(prefers-reduced-motion: reduce)')
    const reduced = () => motion.matches || localStorage.getItem('pitstop.low-resource') === 'true'
    function draw() {
      const run = getRun()
      const now = performance.now()
      if (jobId !== run.job.id || run.elapsed !== sample || !run.playing) {
        sample = run.elapsed
        jobId = run.job.id
        sampledAt = now
      }
      const t = sample + (run.playing ? Math.min((now - sampledAt) / 1000, 0.25) * run.speed : 0)
      const events = run.events.filter(e => e.at <= t)
      const start = events.find(e => e.type === 'job.started')
      const end = events.find(e => e.type === 'job.completed')
      const interrupted = run.cancelled || run.live?.status === 'failed'
      const arrival = start ? (reduced() ? 1 : clamp((t - start.at) / 2)) : 0
      const departure = end ? (reduced() ? 1 : clamp((t - end.at) / 3)) : 0
      const parked = arrival * (1 - departure)
      car.visible = carShadow.visible = !!start && departure < 1
      car.position.set(entry.x + (bay.x - entry.x) * parked, entry.y + (bay.y - entry.y) * parked)
      carShadow.position.copyFrom(car.position)
      car.zIndex = car.y + config.carHeight / 2
      carShadow.zIndex = car.zIndex - 1
      let anyoneWorking = false
      const latest = [...events].reverse()
      for (const { role, path, actor, sprite, strip, tag, state, talk, alert } of actors) {
        const assigned = role === 'foreman' ? undefined : latest.find(e => e.type === 'agent.assigned' && e.role === role)
        const completed = role === 'foreman' ? undefined : latest.find(e => e.type === 'agent.completed' && e.role === role && e.seq > (assigned?.seq ?? 0))
        const working = latest.find(e => (e.type === 'agent.working' && e.role === role) || (e.type === 'check.completed' && e.check.owner === role))?.type === 'agent.working'
        const travel = Math.max(0.4, (path.length - 1) / 5)
        const fraction = interrupted || !assigned ? 0 : completed
          ? 1 - (reduced() ? 1 : clamp((t - completed.at) / travel))
          : reduced() ? 1 : clamp((t - assigned.at) / travel)
        const point = along(path, fraction)
        const moving = fraction > 0 && fraction < 1
        const returning = !!completed
        const dx = returning ? -point.dx : point.dx, dy = returning ? -point.dy : point.dy
        const step = reduced() || interrupted ? 0 : Math.floor(t * 6) % 2
        const onTask = role === 'foreman' ? !!start && !end : !!assigned && !completed && fraction === 1
        const found = !interrupted && events.some(e => e.type === 'finding.created' && e.check.owner === role && t - e.at < 3)
        if (onTask && role !== 'foreman') anyoneWorking = true
        let frame = FRAME.front, bob = 0
        if (moving) {
          if (dx) frame = dx > 0 ? (step ? FRAME.walkRight : FRAME.right) : (step ? FRAME.walkLeft : FRAME.left)
          else { frame = dy > 0 ? FRAME.front : FRAME.back; bob = step ? -0.8 : 0 }
        } else if (found) frame = FRAME.alert
        else if (onTask && working) { frame = FRAME.work; bob = step && role !== 'foreman' ? -0.4 : 0 }
        actor.position.set(point.x, point.y)
        sprite.y = bob
        sprite.texture = strip[frame]
        actor.zIndex = actor.y
        state.text = interrupted ? 'stopped' : found ? 'found issue' : moving ? (returning ? 'returning' : 'on the way') : onTask ? (role === 'foreman' ? 'supervising' : 'working') : completed ? 'done' : 'idle'
        tag.position.set(actor.x, actor.y + 2)
        const said = interrupted ? '' : speech(role, events, t)
        talk.box.visible = !!said
        if (said) talk.set(said)
        talk.box.position.set(actor.x, actor.y - HEIGHT - 1)
        alert.visible = found && !said
        alert.position.set(actor.x + 8, actor.y - HEIGHT + 4)
      }
      car.texture = tex(carHover ? config.carGlow : anyoneWorking ? config.carOpen : config.car)
      car.setSize(config.carWidth * (carHover ? 1.09 : 1), config.carHeight * (carHover ? 1.07 : 1))
    }
    draw()
    app.ticker.maxFPS = reduced() ? 8 : 30
    app.ticker.add(draw)
    app.render()
    host.appendChild(app.canvas)
    app.start()
  } catch (error) {
    signal.removeEventListener('abort', destroy)
    destroy()
    throw error
  }
}
