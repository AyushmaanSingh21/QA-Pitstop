import { _electron as electron } from '@playwright/test'
import { mkdtemp, mkdir, copyFile, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import path from 'node:path'

const directory = path.resolve('docs/verification/desktop-0.3')
await mkdir(directory, {recursive:true})
const profile = await mkdtemp(path.join(tmpdir(),'pitstop-screen-review-'))
delete process.env.ELECTRON_RUN_AS_NODE
const app = await electron.launch({executablePath:path.resolve('desktop/node_modules/electron/dist/electron.exe'),
  args:[path.resolve('desktop'),'--hidden-smoke','--user-data-dir='+profile]})
try {
  const page = await app.firstWindow()
  await app.evaluate(({BrowserWindow})=>{const win=BrowserWindow.getAllWindows()[0];win.webContents.setBackgroundThrottling(false);win.setContentSize(1280,720)})
  await page.setViewportSize({width:1280,height:720})
  const nativeCapture=async file=>{
    await app.evaluate(async({BrowserWindow})=>{await BrowserWindow.getAllWindows()[0].webContents.capturePage(undefined,{stayHidden:true,stayAwake:true})})
    await new Promise(resolve=>setTimeout(resolve,220))
    const bytes=await app.evaluate(async({BrowserWindow})=>(await BrowserWindow.getAllWindows()[0].webContents.capturePage(undefined,{stayHidden:true,stayAwake:true})).toPNG().toString('base64'))
    await writeFile(file,Buffer.from(bytes,'base64'))
  }
  await page.emulateMedia({reducedMotion:'reduce'})
  const button = (name) => page.getByRole('button',{name,exact:true})
  const capture = async name => {
    await page.evaluate(()=>document.fonts.ready)
    await nativeCapture(path.join(directory,name+'.png'))
    const fits=await page.evaluate(()=>document.documentElement.scrollHeight<=innerHeight && document.documentElement.scrollWidth<=innerWidth)
    if(!fits) throw Error('Document overflow on '+name)
  }
  const floor = page.locator('.garage-canvas[aria-busy=false] canvas')
  await page.getByRole('heading',{name:'Your personal QA crew.'}).waitFor()
  await capture('01-welcome')
  await page.getByRole('button',{name:/Try sample/}).click()
  for (const [i,name] of ['workspace','playground','chief','mechanics','readiness'].entries()) {
    if(i===4) await button('Open workshop').waitFor()
    await capture('0'+(i+2)+'-'+name)
    await button(i===4?'Open workshop':'Continue').click()
  }
  await floor.waitFor()
  for (const [theme,name] of [['old-garage','07-classic'],['pit-lane','08-grand-prix']]){
    if(await page.getByLabel('Playground',{exact:true}).inputValue()!==theme) await page.getByLabel('Playground',{exact:true}).selectOption(theme)
    await floor.waitFor()
    await new Promise(resolve=>setTimeout(resolve,850))
    await capture(name)
    if(process.argv.includes('--previews')){
      const preview = path.join('public/art/floors',theme+'-preview.png')
      const rect=await floor.boundingBox()
      const pixels=await app.evaluate(async({BrowserWindow},r)=>(await BrowserWindow.getAllWindows()[0].webContents.capturePage(r,{stayHidden:true})).toPNG().toString('base64'),Object.fromEntries(Object.entries(rect).map(([k,v])=>[k,Math.round(v)])))
      await writeFile(preview,Buffer.from(pixels,'base64'))
      await copyFile(preview,path.join('dist/art/floors',theme+'-preview.png'))
    }
    await page.getByRole('button',{name:/Checkout button unresponsive/}).click()
    await capture(name+'-evidence')
    await page.keyboard.press('Escape')
  }
  const nav=page.getByRole('navigation',{name:'Workshop navigation'})
  const visit=async name=>nav.getByRole('button',{name,exact:true}).click()
  await visit('Projects')
  await button('Add project').click()
  await page.getByLabel('Project name').fill('Release storefront')
  await page.getByLabel('Local website address').fill('http://localhost:5173/')
  await page.getByLabel('Expected behavior').fill('Delivery options appear at checkout.')
  await capture('09-project-editor')
  await button('Save project').click()
  await capture('09-projects')
  for(const [label,name] of [['Crew','10-crew'],['Capabilities','11-capabilities'],['Findings','12-findings'],['Test plans','13-plans'],['Job history','14-history'],['Settings','15-settings'],['Help','16-help']]){
    await visit(label);await capture(name)
  }
  await visit('Workshop')
  await page.clock.install()
  await button('Resume').click()
  await page.clock.fastForward(60000)
  await button('View report').click()
  await page.getByRole('dialog').getByText('Needs repair',{exact:true}).waitFor()
  await capture('17-broken-report')
  await page.getByRole('dialog').getByRole('button',{name:'Rerun',exact:true}).click()
  await page.getByLabel('Demo fixture').selectOption('corrected')
  await page.getByLabel('authorized').check()
  await capture('18-retest-approval')
  await button('Start demo service').click()
  await page.clock.fastForward(60000)
  await visit('Reports')
  await page.getByText('Roadworthy',{exact:true}).waitFor()
  await capture('19-corrected-report')
  await page.clock.resume()
  await button('Service intake').click()
  await page.getByRole('heading',{name:'Service intake'}).waitFor()
  await nativeCapture(path.join(directory,'20-desktop-pairing.png'))
  console.log('Captured setup, both bays, catalog screens, pairing and the recorded broken-to-corrected retest.')
} finally { await app.close() }

