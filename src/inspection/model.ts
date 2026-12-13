export type Specialist = 'wrench' | 'polish' | 'scout' | 'locksmith'
export type Role = Specialist | 'foreman'
export const specialists: Specialist[] = ['wrench', 'polish', 'scout', 'locksmith']
export const crew = {
  wrench: {
    name: 'Wrench',
    role: 'Functional QA',
    color: '#ff8176',
    task: 'Inspecting checkout flow',
  },
  polish: {
    name: 'Polish',
    role: 'Visual QA',
    color: '#f3c560',
    task: 'Checking responsive layouts',
  },
  scout: {
    name: 'Scout',
    role: 'User journeys',
    color: '#8ebcff',
    task: 'Walking customer journeys',
  },
  locksmith: {
    name: 'Locksmith',
    role: 'Security',
    color: '#b892ff',
    task: 'Checking keys, locks and headers',
  },
  foreman: {
    name: 'Crew Chief',
    role: 'Service lead',
    color: '#d9af80',
    task: 'Coordinating the inspection',
  },
} as const

export type Check = {
  id: string
  owner: Specialist
  title: string
  path: string
  expected: string
  actual: string
  steps: string[]
  severity?: 'High' | 'Medium' | 'Low'
  issue?: string
  mandatory: boolean
  result?: 'passed' | 'failed' | 'blocked' | 'inconclusive' | 'untested' | 'not_applicable'
  verification?: 'confirmed' | 'unverified' | 'observed' | 'static'
  /** Full check-up fields: plain-language reason, fix, and how sure PitStop is. */
  category?: string
  surface?: 'browser' | 'project'
  proposed_by?: Specialist
  details?: string[]
  why?: string
  fix?: string
  confidence?: string
  attempts?: {
    status: string
    actual: string
    screenshot?: string
    duration_ms: number
    requests: number
    console_errors: number
    network_errors: number
  }[]
}

export const checks: Check[] = [
  {
    id: 'home',
    owner: 'wrench',
    title: 'Open storefront',
    path: '/',
    expected: 'The catalog opens.',
    actual: 'The catalog and product cards rendered.',
    steps: ['Open the storefront.'],
    mandatory: true,
  },
  {
    id: 'desktop',
    owner: 'polish',
    title: 'Desktop layout',
    path: '/products',
    expected: 'Cards fit the 1440px viewport.',
    actual: 'All product cards fit within the desktop viewport.',
    steps: ['Open the catalog at 1440px.'],
    mandatory: false,
  },
  {
    id: 'checkout',
    owner: 'wrench',
    title: 'Submit checkout',
    issue: 'Checkout button unresponsive',
    path: '/checkout',
    severity: 'High',
    expected: 'Continue moves the shopper to order review.',
    actual: 'The checkout page stayed on the delivery step after Continue was pressed.',
    steps: [
      'Add a canvas tote to the cart.',
      'Open checkout and complete the sample delivery form.',
      'Select Continue and inspect the current step.',
    ],
    mandatory: true,
  },
  {
    id: 'mobile',
    owner: 'polish',
    title: 'Mobile layout',
    issue: 'Mobile layout overflow',
    path: '/products',
    severity: 'Medium',
    expected: 'The catalog fits a 375px viewport.',
    actual: 'The product grid extends 48px beyond the right edge.',
    steps: ['Open the catalog at 375 × 812.', 'Compare the grid width with the viewport.'],
    mandatory: false,
  },
  {
    id: 'returning',
    owner: 'scout',
    title: 'Returning shopper journey',
    path: '/account',
    expected: 'A returning shopper can find their last order.',
    actual: 'The returning-shopper persona reached recent orders from the account menu.',
    steps: ['Use the sample returning-shopper profile.', 'Open Account and select Orders.'],
    mandatory: true,
  },
  {
    id: 'image',
    owner: 'polish',
    title: 'Product image description',
    issue: 'Product image missing alt text',
    path: '/products/tote',
    severity: 'Low',
    expected: 'The tote image has a meaningful accessible name.',
    actual: 'The sample product image has an empty accessible name.',
    steps: [
      'Open the canvas tote product.',
      'Inspect the product image in the accessibility tree.',
    ],
    mandatory: false,
  },
  {
    id: 'cart',
    owner: 'wrench',
    title: 'Update cart quantity',
    path: '/cart',
    expected: 'The total updates with the quantity.',
    actual: 'The subtotal reflected two items.',
    steps: ['Add two totes.', 'Read the cart subtotal.'],
    mandatory: true,
  },
  {
    id: 'secrets',
    owner: 'locksmith',
    title: 'Secrets in browser bundle',
    path: '/',
    expected: 'No server-only API keys appear in the pages and scripts sent to visitors.',
    actual: 'Scanned the storefront page and 3 scripts; no server-only keys found.',
    steps: ['Download the entry page and every same-origin script.', 'Search them for known key formats.'],
    mandatory: true,
  },
  {
    id: 'newcomer',
    owner: 'scout',
    title: 'First-time shopper journey',
    path: '/shipping',
    expected: 'A first-time shopper can find delivery information.',
    actual: 'The first-time shopper reached the shipping guide from the product page.',
    steps: ['Start from a product as a first-time shopper.', 'Find the shipping guide.'],
    mandatory: true,
  },
]

export type Job = {
  id: string
  name: string
  url: string
  description: string
  goals: string
  created: number
  roles: Specialist[]
  fixture: 'broken' | 'corrected' | 'local'
}
type Body =
  | { type: 'job.started' | 'job.completed' | 'job.failed' | 'job.cancelled' | 'plan.created' }
  | { type: 'browser.action'; role?: Specialist }
  | { type: 'agent.assigned' | 'agent.working' | 'agent.completed'; role: Specialist }
  | { type: 'check.completed'; check: Check; passed: boolean }
  | { type: 'finding.created'; check: Check }
export type InspectionEvent = Body & { seq: number; at: number; message: string }

export function timeline(job: Job): InspectionEvent[] {
  const events: InspectionEvent[] = []
  function add(at: number, message: string, body: Body) {
    events.push({ ...body, at, seq: events.length + 1, message })
  }
  add(0, 'Crew Chief opened the service bay.', { type: 'job.started' })
  for (const [i, role] of job.roles.entries()) {
    add(2 + i, crew[role].name + ' assigned to ' + crew[role].role + '.', {
      type: 'agent.assigned',
      role,
    })
  }
  for (const [i, role] of job.roles.entries()) {
    add(7 + i, crew[role].task + '.', { type: 'agent.working', role })
  }
  let time = 10
  for (const check of checks.filter((c) => job.roles.includes(c.owner))) {
    const passed = !check.issue || job.fixture === 'corrected'
    const result = passed && check.issue ? { ...check, actual: check.expected } : check
    add(time, check.title + (passed ? ' passed.' : ' failed.'), {
      type: 'check.completed',
      check: result,
      passed,
    })
    if (!passed) add(time, check.issue!, { type: 'finding.created', check: result })
    time += 4
  }
  for (const role of job.roles) {
    add(time++, crew[role].name + ' returned to station.', { type: 'agent.completed', role })
  }
  add(time + 4, 'Crew Chief filed the service report.', { type: 'job.completed' })
  return events
}

export function snapshot(events: InspectionEvent[], elapsed: number) {
  const seen = new Set<number>()
  const observed = events.filter((e) => e.at <= elapsed && !seen.has(e.seq) && seen.add(e.seq))
  const results = observed.filter((e) => e.type === 'check.completed')
  const findings = observed.filter((e) => e.type === 'finding.created').map((e) => e.check)
  const completed = observed.some((e) => e.type === 'job.completed')
  return { observed, results, findings, completed, passed: results.filter((e) => e.passed).length }
}

export function verdict(job: Job, elapsed: number, cancelled = false) {
  const view = snapshot(timeline(job), elapsed)
  if (cancelled || !view.completed) return 'Incomplete'
  return view.results.some((e) => !e.passed && e.check.mandatory) ? 'Needs repair' : 'Roadworthy'
}
export function clock(seconds: number) {
  return (
    String(Math.floor(seconds / 60)).padStart(2, '0') +
    ':' +
    String(Math.floor(seconds % 60)).padStart(2, '0')
  )
}
export const sample: Job = {
  id: 'PS-0104',
  name: 'Demo Storefront',
  url: 'https://demo-store.example',
  description: 'Sample retail storefront',
  goals: 'Inspect checkout, responsive layout and shopping journeys.',
  created: 0,
  roles: specialists,
  fixture: 'broken',
}
