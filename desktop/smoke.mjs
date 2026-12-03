import { _electron as electron } from '@playwright/test'
import { execFile } from 'node:child_process'
import { promisify } from 'node:util'
import { createServer } from 'node:http'
import { mkdtemp, readFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import path from 'node:path'
import assert from 'node:assert/strict'

const fixture = createServer((_request,response)=>{
  response.writeHead(200,{'Content-Type':'text/html'})
  response.end('<html lang="en"><title>Desktop fixture</title><main style="min-width:440px"><h1>Catalog</h1></main></html>')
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
  await page.locator('input[type=url]').fill('http://127.0.0.1:'+fixture.address().port+'/')
  await page.getByRole('button',{name:'Connect local runner'}).click()
  await page.getByLabel('I authorize').check({timeout:60000})
  await page.getByRole('button',{name:'Start local inspection'}).click()
  await page.getByRole('button',{name:'View report'}).click({timeout:120000})
  assert.match(await page.getByRole('dialog').innerText(), /Needs repair/)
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
  assert.deepEqual(replay.findings.map(f => [f.id, f.verification]), [['layout-375', 'confirmed']])
  console.log('Packaged runner inspected the fixture and exported the independently verified finding.')
} finally {
  await application?.close()
  fixture.close()
}
