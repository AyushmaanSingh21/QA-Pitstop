import { Application, Assets, Container, Graphics, Rectangle, Sprite, Text, Texture } from 'pixi.js'
import 'pixi.js/unsafe-eval' // Use Pixi's static shader bindings under Electron's CSP.
import { crew, specialists, type InspectionEvent, type Role } from '../inspection/model'
import type { RecordEntry } from '../inspection/store'
import type { Selection } from './Garage'
import { playgrounds, walkRoute, type FloorMap, type Playground, type Point } from './floorMap'

type Run = RecordEntry & { playing: boolean; speed: number; events: InspectionEvent[] }
const roles: Role[] = [...specialists, 'foreman']
const root = '/art/floors/'
const clamp = (n: number) => Math.max(0, Math.min(1, n))

function cut(sheet: Texture, w: number, h: number, columns: number, index: number) {
  return new Texture({ source: sheet.source, frame: new Rectangle(index % columns * w, Math.floor(index / columns) * h, w, h) })
}

function along(path: Point[], fraction: number, returning: boolean) {
  const distance = clamp(fraction) * (path.length - 1)
  const index = Math.min(Math.floor(distance), Math.max(0, path.length - 2))
  const a = path[index], b = path[index + 1] ?? a
  const dx = b.x - a.x, dy = b.y - a.y, direction = returning ? -1 : 1
  return {
    x: a.x + dx * (distance - index),
    y: a.y + dy * (distance - index),
    frame: dx ? (dx * direction > 0 ? 7 : 5) : (dy * direction > 0 ? 1 : 3),
  }
}

function selectable(target: Container, action: () => void) {
  target.eventMode = 'static'
  target.cursor = 'pointer'
  target.on('pointertap', action)
}

export async function createGarage(host: HTMLElement, theme: Playground, select: (id: Selection) => void, getRun: () => Run, signal: AbortSignal) {
  const config = playgrounds[theme]
  const response = await fetch(root + theme + '.tmj', { signal })
  if (!response.ok) throw Error('Unable to load playground map')
  const map: FloorMap = await response.json()
  const backdrops = map.layers.flatMap(layer => layer.visible && layer.image ? [root + layer.image] : [])
  const urls = [...backdrops, ...map.tilesets.map(set => root + set.image), config.car, ...roles.map(id => '/art/' + id + '.png')]
  Assets.setPreferences({ preferWorkers: false })
  const absolute = (path: string) => new URL(path, document.baseURI).href
  const textures = await Assets.load<Texture>(urls.map(absolute))
  const sheets = Object.fromEntries(urls.map(path => [path, textures[absolute(path)]]))
  if (signal.aborted) return
  for (const tex of Object.values(sheets)) tex.source.scaleMode = 'nearest'
  const anchors = new Map(map.layers.find(layer => layer.name === 'Anchors')?.objects?.map(o => [o.name, o]))
  const anchor = (name: string) => {
    const point = anchors.get(name)
    if (!point) throw Error('Missing floor anchor ' + name)
    return point
  }
  const routes = roles.map(role => role === 'foreman' ? [anchor('foreman.home')] : walkRoute(map, anchor(role + '.home'), anchor(role + '.work')))
  const entry = anchor('entry'), bay = anchor('car')
  const app = new Application()
  const width = map.width * map.tilewidth, height = map.height * map.tileheight
  await app.init({ width: width * 2, height: height * 2, preference: ['webgl', 'canvas'], antialias: false, autoStart: false, roundPixels: true, background: '#272c2e' })
  const frames: Texture[] = []
  function destroy() {
    app.destroy({ removeView: true }, { children: true })
    for (const texture of frames) texture.destroy(false)
  }
  if (signal.aborted) { destroy(); return }
  signal.addEventListener('abort', destroy, { once: true })
  try {
    app.stage.scale.set(2)
    const depth = new Container()
    depth.sortableChildren = true
    const labels = new Container()
    const tiles = new Map<number, Texture>()
    for (const set of map.tilesets) {
      for (let i = 0; i < set.tilecount; i++) {
        const texture = cut(sheets[root + set.image], set.tilewidth, set.tileheight, set.columns, i)
        tiles.set(set.firstgid + i, texture)
        frames.push(texture)
      }
    }
    for (const layer of map.layers) {
      if (!layer.visible) continue
      if (layer.type === 'imagelayer' && layer.image) {
        const room = app.stage.addChild(new Sprite(sheets[root + layer.image]))
        room.setSize(width,height)
        room.eventMode = 'none'
      } else if (layer.type === 'tilelayer') {
        const plane = app.stage.addChild(new Container())
        plane.eventMode = 'none'
        layer.data?.forEach((gid, i) => {
          if (!gid) return
          const tile = plane.addChild(new Sprite(tiles.get(gid)))
          tile.position.set(i % map.width * map.tilewidth, Math.floor(i / map.width) * map.tileheight)
        })
        plane.cacheAsTexture({ resolution: 1, antialias: false })
      } else if (layer.name === 'Furniture') {
        for (const obj of layer.objects ?? []) {
          const prop = depth.addChild(new Sprite(tiles.get(obj.gid!)))
          prop.anchor.set(0, 1)
          prop.position.set(obj.x, obj.y)
          prop.zIndex = obj.y
        }
      }
    }
    app.stage.addChild(depth, labels)
    const car = depth.addChild(new Sprite(sheets[config.car]))
    car.anchor.set(0.5)
    car.setSize(config.carWidth, config.carHeight)
    selectable(car, () => select('car'))
    const actors = roles.map((role, index) => {
      const strip = Array.from({ length: 12 }, (_, i) => cut(sheets['/art/' + role + '.png'], 32, 40, 12, i))
      frames.push(...strip)
      const actor = depth.addChild(new Container())
      actor.addChild(new Graphics().ellipse(0, 0, 7, 2).fill({ color: 0x161c20, alpha: 0.38 }))
      const sprite = actor.addChild(new Sprite(strip[0]))
      sprite.anchor.set(0.5, 0.8)
      sprite.scale.set(0.82)
      selectable(actor, () => select(role))
      const tag = labels.addChild(new Container())
      const text = new Text({ text: crew[role].name, resolution: 2, style: { fontFamily: 'monospace', fontSize: 7, fontWeight: 'bold', fill: '#fff3dc' } })
      text.anchor.set(0.5, 1)
      tag.addChild(new Graphics().roundRect(-text.width / 2 - 3, -text.height - 2, text.width + 6, text.height + 3, 2).fill({ color: 0x212728, alpha: 0.93 }), text)
      selectable(tag, () => select(role))
      const alert = tag.addChild(new Text({ text: '!', resolution: 2, style: { fontFamily: 'monospace', fontSize: 10, fill: '#ffd36e', fontWeight: 'bold' } }))
      alert.position.set(text.width / 2 + 4, -12)
      return { role, path: routes[index], actor, sprite, tag, strip, alert }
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
      car.visible = !!start && departure < 1
      car.position.set(entry.x + (bay.x - entry.x) * parked, entry.y + (bay.y - entry.y) * parked)
      car.zIndex = car.y + config.carHeight / 2
      const latest = [...events].reverse()
      for (const { role, path, actor, sprite, strip, tag, alert } of actors) {
        const assigned = latest.find(e => e.type === 'agent.assigned' && e.role === role)
        const completed = latest.find(e => e.type === 'agent.completed' && e.role === role && e.seq > (assigned?.seq ?? 0))
        const working = latest.find(e => (e.type === 'agent.working' && e.role === role) || (e.type === 'check.completed' && e.check.owner === role))?.type === 'agent.working'
        const travel = Math.max(0.3, (path.length - 1) / 4)
        const fraction = interrupted || !assigned ? 0 : completed
          ? 1 - (reduced() ? 1 : clamp((t - completed.at) / travel))
          : reduced() ? 1 : clamp((t - assigned.at) / travel)
        const point = along(path, fraction, !!completed)
        const step = reduced() || interrupted ? 0 : Math.floor(t * 4) % 2
        const onTask = role === 'foreman' ? !!start && !end : working && !completed && fraction === 1
        const frame = fraction > 0 && fraction < 1 ? point.frame + step : onTask && !interrupted ? 9 + step : completed ? 11 : 0
        actor.position.set(Math.round(point.x), Math.round(point.y))
        actor.zIndex = actor.y
        tag.position.set(actor.x, actor.y - 27)
        sprite.texture = strip[frame]
        alert.visible = !interrupted && events.some(e => e.type === 'finding.created' && e.check.owner === role && t - e.at < 3)
      }
    }
    draw()
    app.ticker.maxFPS = reduced() ? 8 : 24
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
