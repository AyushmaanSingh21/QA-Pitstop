import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { walkRoute, type FloorMap } from '../src/garage/floorMap'
import { specialists } from '../src/inspection/model'

for (const room of ['old-garage', 'pit-lane']) {
  test(room + ' has distinct reachable service positions on its authored grid', () => {
    const map: FloorMap = JSON.parse(readFileSync(new URL('../public/art/floors/' + room + '.tmj', import.meta.url), 'utf8'))
    const anchors = new Map(map.layers.find(layer => layer.name === 'Anchors')!.objects!.map(p => [p.name, p]))
    const slots = new Set<string>()
    for (const role of specialists) {
      const home = anchors.get(role + '.home')!
      const work = anchors.get(role + '.work')!
      assert.ok(walkRoute(map, home, work).length > 1)
      slots.add([Math.floor(work.x / map.tilewidth), Math.floor(work.y / map.tileheight)].join(','))
      assert.throws(() => walkRoute(map, { x: home.x + map.width * map.tilewidth, y: home.y - map.tileheight }, work), /outside map bounds/)
    }
    assert.equal(slots.size, specialists.length)
  })
}
