import { _electron as electron } from '@playwright/test'
import { execFile } from 'node:child_process'
import { promisify } from 'node:util'
import { createServer } from 'node:http'
import { mkdtemp, readFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import path from 'node:path'
import assert from 'node:assert/strict'

const fixture = createServer((request,response)=>{
  response.writeHead(200,{'Content-Type':'text/html'})
  if (request.url === '/orders') {
    response.end('<main><h1>Order history</h1></main>')
    return
  }
  response.end(`<html lang="en"><title>Desktop fixture</title><main style="min-width:440px"><h1>Catalog</h1><a href="/orders">Orders</a><button type="button" onclick="document.querySelector('#sizes').hidden=false">Show sizes</button><h2 id="sizes" hidden>Available sizes</h2></main></html>`)
})
await new Promise(resolve=>fixture.listen(0,'127.0.0.1',resolve))
let application
delete process.env.ELECTRON_RUN_AS_NODE
try {
  const profile = await mkdtemp(path.join(tmpdir(),'pitstop-desktop-'))
  const executablePath = process.argv[2] && path.resolve(process.argv[2])
  const args = executablePath ? [] : [path.resolve('desktop')]
  application = await electron.launch({executablePath:executablePath || path.resolve('desktop/node_modules/electron/dist/electron.exe'),
    args:[...args,'--hidden-smoke','--user-data-dir='+profile]})
  const page = await application.firstWindow()
  await page.getByRole('button',{name:/Try sample/}).click()
  for(let step=1;step<=4;step++) await page.getByRole('button',{name:'Continue',exact:true}).click()
  await page.getByRole('button',{name:'Open workshop'}).click()
  await page.locator('.garage-canvas[aria-busy="false"] canvas').waitFor()
  await page.getByRole('button', {name:'Service intake'}).click()
  await page.locator('#target').fill('http://127.0.0.1:'+fixture.address().port+'/')
  // The basic suite keeps this smoke test fast; the full check-up has its own backend tests.
  await page.getByLabel(/Full check-up/).uncheck()
  await page.getByRole('button',{name:'Connect local runner'}).click()
  await page.getByLabel('Check an in-page button').check({timeout:60000})
  await page.getByLabel('Button name').fill('Show sizes')
  await page.getByLabel('Heading expected after clicking').fill('Available sizes')
  await page.getByLabel('Check a navigation journey').check()
  await page.getByLabel('User role').fill('Customer')
  await page.getByLabel('Link name').fill('Orders')
  await page.getByLabel('Destination path').fill('/orders')
  await page.getByLabel('Heading expected at destination').fill('Order history')
  await page.getByLabel('I authorize').check()
  await page.getByRole('button',{name:'Start local inspection'}).click()
  await page.getByRole('button',{name:'View report'}).click({timeout:120000})
  assert.match(await page.getByRole('region', {name:'Service report'}).innerText(), /Needs repair/)
  async function download(button, filename) {
    const destination = path.join(profile, filename)
    await application.evaluate(({session}, file) => {
      globalThis.downloadComplete = new Promise(resolve => {
        session.defaultSession.once('will-download', (_event, item) => {
          item.setSavePath(file)
          item.once('done', (_event, state) => resolve(state))
        })
      })
    }, destination)
    await page.getByRole('button', {name: button}).click()
    assert.equal(await application.evaluate(() => Promise.race([
      globalThis.downloadComplete, new Promise(resolve => setTimeout(()=>resolve('timeout'),15000))
    ])), 'completed')
    return destination
  }
  const suitePath = await download('Export replay suite', 'suite.json')
  const suite = JSON.parse(await readFile(suitePath, 'utf8'))
  assert.equal(suite.url, 'http://127.0.0.1:'+fixture.address().port+'/')
  const reportPath = await download('Export Markdown', 'smoke-report.md')
  const report = await readFile(reportPath, 'utf8')
  assert.match(report, /Needs repair/)
  assert.match(report, /Attempt 2: failed/)
  assert.match(report, /## Route coverage/)
  const runtime = executablePath
    ? path.join(path.dirname(executablePath), 'resources', 'runtime')
    : path.resolve('desktop/runtime')
  const { stdout } = await promisify(execFile)(path.join(runtime, 'pitstop-runner', 'pitstop-runner.exe'), [
    'inspect', '--suite', suitePath, '--authorize-origin', new URL(suite.url).origin,
    '--data', path.join(profile, 'replay'),
  ], {timeout:120000, windowsHide:true, env:{...process.env, PLAYWRIGHT_BROWSERS_PATH:path.join(runtime,'browsers')}})
  const replay = JSON.parse(stdout)
  assert.equal(replay.verdict, 'Needs repair')
  for (const id of ['action', 'journey-0']) {
    assert.equal(replay.checks.find(check => check.id === id)?.result, 'passed')
  }
  assert.deepEqual(replay.findings.map(f => [f.id, f.verification]), [['layout-375', 'confirmed']])
  await page.getByRole('button', {name:'Back to floor'}).click()
  await page.getByRole('button', {name:'Crew tasks', exact:true}).click()
  const visualChecks = page.getByRole('region', {name:'Polish assignments'})
  const overflow = visualChecks.locator('details').filter({hasText:'Layout at 375px'})
  await overflow.locator('summary').click()
  await overflow.getByRole('button', {name:'Open evidence'}).click()
  assert.match(await page.getByRole('dialog').innerText(), /Fresh-context replay/)
  console.log('Packaged runner inspected the fixture and exported the independently verified finding.')
} finally {
  await application?.close()
  fixture.close()
}
