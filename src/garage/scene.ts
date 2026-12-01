import Phaser from 'phaser'
import map from './workshop.tmj.json'
import { crew, type InspectionEvent, type Role } from '../inspection/model'
import type { RecordEntry } from '../inspection/store'
import type { Selection } from './Garage'

type Run = RecordEntry & { playing: boolean; speed: number; events: InspectionEvent[] }
type Point = { x: number; y: number }
const roles: Role[] = ['wrench', 'polish', 'scout', 'foreman']
const routes = Object.fromEntries(
  map.layers[0].objects.map((obj) => [
    obj.name,
    obj.polyline.map((p) => ({ x: p.x + obj.x, y: p.y + obj.y })),
  ]),
) as Record<Role, Point[]>

function trace(points: Point[], fraction: number) {
  if (points.length === 1) return { ...points[0], direction: 0 }
  const lengths = points.slice(1).map((p, i) => Math.hypot(p.x - points[i].x, p.y - points[i].y))
  let distance = Phaser.Math.Clamp(fraction, 0, 1) * lengths.reduce((a, b) => a + b, 0)
  for (let i = 0; i < lengths.length; i++) {
    const a = points[i],
      b = points[i + 1],
      dx = b.x - a.x,
      dy = b.y - a.y
    if (distance <= lengths[i] || i === lengths.length - 1) {
      return {
        x: a.x + (dx * distance) / lengths[i],
        y: a.y + (dy * distance) / lengths[i],
        direction: Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 7 : 5) : dy > 0 ? 1 : 3,
      }
    }
    distance -= lengths[i]
  }
  return { ...points[0], direction: 0 }
}

export function createGarage(
  host: HTMLElement,
  select: (actor: Selection) => void,
  getRun: () => Run,
) {
  class Workshop extends Phaser.Scene {
    private car!: Phaser.GameObjects.Image
    private actors = new Map<
      Role,
      {
        sprite: Phaser.GameObjects.Sprite
        tag: Phaser.GameObjects.Text
        warn: Phaser.GameObjects.Text
      }
    >()
    private shutter!: Phaser.GameObjects.Image
    private previousId = ''
    private motion = window.matchMedia('(prefers-reduced-motion: reduce)')
    private lastSample = -1
    private sampleAt = 0
    preload() {
      for (const asset of ['garage', 'car', 'toolbox', 'diagnostics'])
        this.load.image(asset, '/art/' + asset + '.png')
      for (const role of roles)
        this.load.spritesheet(role, '/art/' + role + '.png', { frameWidth: 32, frameHeight: 40 })
    }
    create() {
      this.add.image(0, 0, 'garage').setOrigin(0).setDisplaySize(960, 540)
      const architecture = this.textures.get('garage')
      architecture.add('shutter', 0, 399, 27, 220, 80)
      architecture.add('floor', 0, 253, 151, 36, 38)
      this.add.rectangle(399, 27, 220, 80, 0x171819).setOrigin(0)
      this.shutter = this.add.image(399, 27, 'garage', 'shutter').setOrigin(0)
      for (const y of [161, 337, 501]) {
        this.add.image(219, y, 'garage', 'floor').setDisplaySize(39, 39)
      }
      for (const [i, role] of (['wrench', 'polish', 'scout'] as const).entries()) {
        this.add.text(31, [22, 208, 379][i], crew[role].role.toUpperCase(), {
          fontFamily: 'monospace',
          fontSize: '12px',
          fontStyle: 'bold',
          color: crew[role].color,
          backgroundColor: '#221e1b',
          padding: { x: 6, y: 3 },
        })
      }
      this.add.image(660, 404, 'toolbox').setDisplaySize(53, 41)
      this.add.image(350, 321, 'diagnostics').setDisplaySize(34, 45)
      this.car = this.add
        .image(514, 309, 'car')
        .setDisplaySize(158, 237)
        .setDepth(2)
        .setInteractive({ useHandCursor: true })
        .on('pointerdown', () => select('car'))
      const doorway = this.make.graphics().fillStyle(0xffffff).fillRect(0, 45, 960, 495)
      this.car.setMask(doorway.createGeometryMask())
      for (const role of roles) {
        const sprite = this.add
          .sprite(0, 0, role, 0)
          .setOrigin(0.5, 0.8)
          .setScale(1.6)
          .setDepth(4)
          .setInteractive({ useHandCursor: true })
          .on('pointerdown', () => select(role))
        const tag = this.add
          .text(0, 0, crew[role].name, {
            fontFamily: 'monospace',
            fontSize: '15px',
            fontStyle: 'bold',
            resolution: 2,
            color: '#fff7e9',
            backgroundColor: '#1b1919',
            padding: { left: 7, right: 7, top: 3, bottom: 3 },
          })
          .setOrigin(0.5, 1)
          .setDepth(5)
          .setInteractive({ useHandCursor: true })
          .on('pointerdown', () => select(role))
        const warn = this.add
          .text(0, 0, '!', {
            fontFamily: 'monospace',
            fontSize: '16px',
            fontStyle: 'bold',
            backgroundColor: '#e8b147',
            color: '#201e19',
            padding: { left: 4, right: 4 },
          })
          .setDepth(6)
        this.actors.set(role, { sprite, tag, warn })
      }
    }
    update(now: number) {
      if (!this.car) return
      if (host.getAttribute('aria-busy') === 'true') host.setAttribute('aria-busy', 'false')
      const run = getRun()
      if (this.previousId !== run.job.id) {
        this.previousId = run.job.id
        this.lastSample = -1
      }
      if (this.lastSample !== run.elapsed || !run.playing) {
        this.lastSample = run.elapsed
        this.sampleAt = now
      }
      const t =
        run.elapsed + (run.playing ? Math.min((now - this.sampleAt) / 1000, 0.25) * run.speed : 0)
      const end = run.events.find((e) => e.type === 'job.completed')?.at ?? Infinity
      const ease = (n: number) =>
        this.motion.matches
          ? +(n >= 0.5)
          : Phaser.Math.Easing.Sine.InOut(Phaser.Math.Clamp(n, 0, 1))
      const carY = 309 - 430 * (1 - ease(t / 2)) - 430 * ease((t - end) / 3)
      this.car
        .setY(carY)
        .setVisible(t < end + 3 && (!run.live || run.events.some((e) => e.type === 'job.started')))
      const open =
        t < 2
          ? 1 - ease((t - 1.65) / 0.35)
          : ease((t - end) / 0.5) * (1 - ease((t - end - 2.5) / 0.5))
      this.shutter.setDisplaySize(220, Math.max(1, 80 * (1 - open)))
      for (const role of roles) {
        const { sprite, tag, warn } = this.actors.get(role)!
        const routesOut = routes[role]
        const assigned =
          run.events.find((e) => e.type === 'agent.assigned' && e.role === role)?.at ?? Infinity
        const working =
          run.events.find((e) => e.type === 'agent.working' && e.role === role)?.at ?? Infinity
        const done =
          run.events.find((e) => e.type === 'agent.completed' && e.role === role)?.at ?? Infinity
        const returning = t >= done
        const f =
          run.cancelled || t < assigned
            ? 0
            : returning
              ? 1 - ease((t - done) / 3)
              : ease((t - assigned) / Math.max(0.001, working - assigned))
        const path = returning ? [...routesOut].reverse() : routesOut
        const position = trace(path, returning ? 1 - f : f)
        const step = this.motion.matches ? 0 : Math.floor(t * 5) % 2
        const frame =
          f > 0 && f < 1 ? position.direction + step : f === 1 ? 9 + step : returning ? 11 : 0
        sprite.setPosition(position.x, position.y).setFrame(frame)
        tag.setPosition(position.x, position.y - 49)
        const hasWarning = run.events.some(
          (e) =>
            e.type === 'finding.created' && e.check.owner === role && t >= e.at && t < e.at + 3,
        )
        warn.setPosition(position.x + 16, position.y - 38).setVisible(hasWarning && !run.cancelled)
      }
    }
  }
  return new Phaser.Game({
    type: Phaser.CANVAS,
    parent: host,
    width: 960,
    height: 540,
    backgroundColor: '#2d2724',
    scene: Workshop,
    pixelArt: true,
    roundPixels: true,
    audio: { noAudio: true },
    banner: false,
    fps: { target: 30 },
    scale: { mode: Phaser.Scale.FIT, autoCenter: Phaser.Scale.CENTER_BOTH },
  })
}
