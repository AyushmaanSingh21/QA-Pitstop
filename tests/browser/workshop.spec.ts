import { test, expect } from '@playwright/test'

test('the car and specialist sprites open their corresponding inspectors', async ({ page }) => {
  await page.goto('/')
  const canvas = page.locator('.garage-canvas[aria-busy="false"] canvas')
  await expect(canvas).toBeVisible()
  async function selectSprite(x: number, y: number, title: string) {
    const bounds = await canvas.boundingBox()
    if (!bounds) throw Error('Garage has no display bounds')
    await canvas.click({
      position: { x: (bounds.width * x) / 960, y: (bounds.height * y) / 540 },
    })
    await expect(page.getByRole('dialog', { name: title, exact: true })).toBeVisible()
    await page.keyboard.press('Escape')
  }
  // Positions follow the painted-room anchors (480 x 288 world, drawn into a 960 x 540 frame).
  await selectSprite(480, 345, 'Job summary')
  await selectSprite(464, 425, 'Wrench')
  const picker = page.getByRole('combobox', { name: 'Playground' })
  await picker.selectOption('pit-lane')
  await expect(canvas).toBeVisible()
  await selectSprite(480, 290, 'Job summary')
  await selectSprite(496, 400, 'Wrench')
  await expect(page.getByRole('button', { name: /Checkout button unresponsive/ })).toBeVisible()
  await page.reload()
  await expect(picker).toHaveValue('pit-lane')
  await picker.selectOption('old-garage')
  await expect(canvas).toHaveCount(1)
})

test('the garage opens evidence, completes a broken fixture and exports its report', async ({
  page,
}) => {
  const errors: string[] = []
  page.on('pageerror', (error) => errors.push(error.message))
  await page.goto('/')
  await expect(page.locator('canvas')).toBeVisible()
  await page.getByRole('button', { name: /Checkout button unresponsive/ }).click()
  await expect(page.getByRole('dialog')).toContainText(
    'The checkout page stayed on the delivery step',
  )
  const evidence = page.getByAltText('Illustrative local storefront for Submit checkout')
  await expect(evidence).toBeVisible()
  await expect.poll(() => evidence.evaluate((el) => (el as HTMLImageElement).naturalWidth)).toBeGreaterThan(0)
  await page.keyboard.press('Escape')
  await page.getByRole('button', { name: /Wrench Functional QA/ }).click()
  await expect(page.getByRole('dialog')).toContainText('Recent actions')
  await page.keyboard.press('Escape')
  await page.clock.install()
  await page.getByRole('button', { name: 'Resume', exact: true }).click()
  await page.clock.fastForward(60000)
  await page.getByRole('button', { name: 'View report' }).click()
  await expect(page.getByRole('dialog')).toContainText('Needs repair')
  await expect(page.getByRole('dialog')).toContainText('8 of 8 checks executed')
  const download = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Export Markdown' }).click()
  expect((await download).suggestedFilename()).toMatch(/demo-report.md$/)
  expect(errors).toEqual([])
})

test('new corrected jobs complete and survive reload in local history', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: 'New service', exact: true }).click()
  await page.getByLabel('Job name').fill('Release candidate')
  await page.getByLabel('Target URL').fill('https://staging.example')
  await page.getByLabel('App description').fill('Sample shop')
  await page.getByLabel('Test objectives').fill('Inspect mobile checkout')
  await page.getByLabel('Demo fixture').selectOption('corrected')
  await page.getByLabel('I’m authorized').check()
  await page.clock.install()
  await page.getByRole('button', { name: 'Start demo service' }).click()
  await page.clock.fastForward(60000)
  await page.getByRole('button', { name: 'View report' }).click()
  await expect(page.getByRole('dialog')).toContainText('Roadworthy')
  await page.keyboard.press('Escape')
  await page.reload()
  await page.getByRole('button', { name: 'Job history' }).click()
  await page.getByRole('button', { name: /Release candidate/ }).click()
  await expect(page.getByRole('button', { name: 'View report' })).toBeVisible()
})

test('a mobile user can cancel, inspect the partial report and visit the landing page', async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await page.emulateMedia({ reducedMotion: 'reduce' })
  await page.goto('/')
  await page.getByRole('button', { name: 'Cancel', exact: true }).click()
  await page.getByRole('button', { name: 'Cancel service' }).click()
  await page.getByRole('button', { name: 'View report' }).click()
  await expect(page.getByRole('dialog')).toContainText('Incomplete')
  await page.keyboard.press('Escape')
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  await page.getByRole('button', { name: 'PitStop QA home' }).click()
  await page.getByRole('button', { name: /Try sample/ }).click()
  for(let step=1;step<=4;step++) await page.getByRole('button',{name:'Continue',exact:true}).click()
  await page.getByRole('button',{name:'Open workshop'}).click()
  await expect(page.getByRole('heading', { name: 'Service garage.' })).toBeVisible()
})


test('crew tasks show the check expectation and recorded result', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: 'Crew tasks', exact: true }).click()
  const tasks = page.getByRole('region', { name: 'Wrench assignments' })
  const checkout = tasks.locator('details').filter({ hasText: 'Submit checkout' })
  await checkout.locator('summary').click()
  await expect(checkout).toContainText('failed')
  await expect(checkout).toContainText('The checkout page stayed on the delivery step')
  await checkout.getByRole('button', { name: 'Open evidence' }).click()
  await expect(page.getByRole('dialog')).toContainText('Reproduction steps')
  await page.keyboard.press('Escape')
  await page.getByRole('button', { name: 'Floor', exact: true }).click()
  await expect(page.locator('.garage-canvas canvas')).toBeVisible()
})


test('docked crew selection keeps the floor interactive and restores the feed', async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 })
  await page.goto('/')
  const canvas = page.locator('.garage-canvas[aria-busy="false"] canvas')
  await expect(canvas).toBeVisible()
  await page.getByRole('button', { name: 'Collapse crew sidebar' }).click()
  await page.getByRole('button', { name: /Wrench Functional QA/ }).click()
  await expect(page.getByRole('dialog', { name: 'Wrench' })).toBeVisible()
  await page.getByRole('button', { name: /Polish Visual QA/ }).click()
  await expect(page.getByRole('dialog', { name: 'Polish' })).toBeVisible()
  const floor = await canvas.boundingBox()
  const dock = await page.getByRole('dialog').boundingBox()
  expect(floor!.x + floor!.width).toBeLessThanOrEqual(dock!.x)
  await page.keyboard.press('Escape')
  await expect(page.getByRole('button', { name: /Checkout button unresponsive/ })).toBeVisible()
  await page.getByRole('button', { name: 'Expand crew sidebar' }).click()
})

test('a failed floor load preserves the ticket and recovers beside its evidence', async ({ page }) => {
  const map = '**/art/floors/old-garage.tmj'
  await page.route(map, route => route.fulfill({ status: 503, body: '' }))
  await page.goto('/')
  const retry = page.getByRole('button', { name: 'Retry floor' })
  await expect(retry).toBeVisible()
  await page.getByRole('button', { name: /Checkout button unresponsive/ }).click()
  const evidence = page.getByRole('dialog', { name: 'Checkout button unresponsive' })
  await expect(evidence).toContainText('Reproduction steps')
  await page.unroute(map)
  await retry.click()
  await expect(page.locator('.garage-canvas[aria-busy="false"] canvas')).toBeVisible()
  await expect(evidence).toBeVisible()
  await expect(retry).toHaveCount(0)
})
