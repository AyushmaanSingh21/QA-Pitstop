export const playgrounds = {
  'old-garage': {
    name: 'Classic Garage',
    blurb: 'A brick service bay for a friendly, versatile crew.',
    preview: '/art/v2/rooms/classic-preview.webp',
    car: '/art/v2/cars/coupe.png',
    carOpen: '/art/v2/cars/coupe-open.png',
    carGlow: '/art/v2/cars/coupe-glow.png',
    carWidth: 62,
    carHeight: 95,
  },
  'pit-lane': {
    name: 'Grand Prix Pit Lane',
    blurb: 'A race-ready pit box built for speed.',
    preview: '/art/v2/rooms/grand-prix-preview.webp',
    car: '/art/v2/cars/formula.png',
    carOpen: '/art/v2/cars/formula-open.png',
    carGlow: '/art/v2/cars/formula-glow.png',
    carWidth: 60,
    carHeight: 99,
  },
} as const
export type Playground = keyof typeof playgrounds
export type Point = { x: number; y: number }
type MapObject = Point & { name: string; gid?: number; width?: number; height?: number }
export type FloorMap = {
  width: number
  height: number
  tilewidth: number
  tileheight: number
  tilesets: { image: string; firstgid: number; tilecount: number; columns: number; tilewidth: number; tileheight: number }[]
  layers: { name: string; type: string; visible: boolean; image?: string; data?: number[]; objects?: MapObject[] }[]
}

/** Find an orthogonal route between two named Tiled points, in world pixels. */
export function walkRoute(map: FloorMap, from: Point, to: Point): Point[] {
  const collision = map.layers.find(layer => layer.name === 'Collision')?.data
  if (!collision || collision.length !== map.width * map.height) throw Error('Missing walkability grid')
  const cell = (p: Point) => {
    const x = Math.floor(p.x / map.tilewidth)
    const y = Math.floor(p.y / map.tileheight)
    if (!Number.isFinite(x) || !Number.isFinite(y) || x < 0 || y < 0 || x >= map.width || y >= map.height)
      throw Error('Crew anchor outside map bounds')
    return y * map.width + x
  }
  const start = cell(from), goal = cell(to)
  if (collision[start] !== 0 || collision[goal] !== 0) throw Error('Crew anchor outside walkable floor')
  const previous = new Map<number, number>([[start, start]])
  const queue = [start]
  for (let head = 0; head < queue.length && !previous.has(goal); head++) {
    const here = queue[head], x = here % map.width, y = Math.floor(here / map.width)
    for (const [nx, ny] of [[x, y - 1], [x + 1, y], [x, y + 1], [x - 1, y]]) {
      if (nx < 0 || nx >= map.width || ny < 0 || ny >= map.height) continue
      const next = ny * map.width + nx
      if (collision[next] || previous.has(next)) continue
      previous.set(next, here)
      queue.push(next)
    }
  }
  if (!previous.has(goal)) throw Error('Crew station cannot reach the service bay')
  const path = []
  for (let at = goal; at !== start; at = previous.get(at)!) {
    path.push({ x: (at % map.width + 0.5) * map.tilewidth, y: (Math.floor(at / map.width) + 0.5) * map.tileheight })
  }
  return [from, ...path.reverse()]
}
