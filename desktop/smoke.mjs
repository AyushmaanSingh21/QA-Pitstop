import { _electron as electron } from '@playwright/test'
import { createServer } from 'node:http'
import { mkdtemp } from 'node:fs/promises'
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
  const executablePath = process.argv[2]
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
  console.log('Packaged runner completed a real inspection and opened the report.')
} finally {
  await application?.close()
  fixture.close()
}
