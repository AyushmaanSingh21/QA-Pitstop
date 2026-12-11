const { app, BrowserWindow, dialog, ipcMain, net, protocol, session, safeStorage } = require('electron')
if (require('electron-squirrel-startup')) return
const fs = require('node:fs')
const { spawn } = require('node:child_process')
const { randomBytes } = require('node:crypto')
const path = require('node:path')
const { pathToFileURL } = require('node:url')
const { createInterface } = require('node:readline')
const { setTimeout: delay } = require('node:timers/promises')

const setup = pathToFileURL(path.join(__dirname, 'setup.html')).href
const preview = 'pitstop://playground/'
protocol.registerSchemesAsPrivileged([{scheme:'pitstop', privileges:{standard:true, secure:true, supportFetchAPI:true, corsEnabled:true}}])
function previewFiles() {
  const dist = app.isPackaged
    ? path.join(process.resourcesPath, 'runtime', 'pitstop-runner', '_internal', 'dist')
    : path.resolve(__dirname, '..', 'dist')
  protocol.handle('pitstop', async request => {
    const url = new URL(request.url)
    if (request.method !== 'GET' || url.hostname !== 'playground') return new Response(null, {status:404})
    const asset = url.pathname === '/' ? '/index.html' : url.pathname
    if (!/^\/(?:index\.html|flag\.svg|(?:assets|art|evidence)\/[\w./-]+)$/.test(asset) || asset.split('/').includes('..')) return new Response(null, {status:404})
    const file = path.join(dist, asset.slice(1))
    if (!fs.existsSync(file) || !fs.statSync(file).isFile()) return new Response(null, {status:404})
    const response = await net.fetch(pathToFileURL(file).href)
    const headers = new Headers(response.headers)
    headers.set('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self'; object-src 'none'; frame-src 'none'; base-uri 'none'")
    return new Response(response.body, {headers})
  })
}
let win, child, origin, token, closing = false
function trusted(event, expected) {
  return win && event.sender === win.webContents && event.senderFrame === win.webContents.mainFrame && event.senderFrame.url === expected
}
ipcMain.handle('runner-token', event => {
  if (!origin || !trusted(event, origin + '/local')) throw Error('Unavailable')
  return token
})
ipcMain.handle('preview-floor', event => {
  if (!trusted(event, setup) || child) throw Error('Unavailable')
  return win.loadURL(preview)
})
function fromWorkshop(event) {
  return event.sender === win?.webContents && event.senderFrame === win.webContents.mainFrame &&
    event.senderFrame.url.split('#')[0] === preview
}
function runtimeDir() {
  return app.isPackaged ? path.join(process.resourcesPath, 'runtime') : path.join(__dirname, 'runtime')
}
let intakeDefaults = null
let connectedSite = ''
ipcMain.handle('workshop-home', event => {
  if (!origin || !trusted(event, origin + '/local')) throw Error('Unavailable')
  return win.loadURL(preview)
})
ipcMain.handle('service-intake', async (event, defaults) => {
  if (!fromWorkshop(event)) throw Error('Unavailable')
  if (child && origin) {
    if (!defaults?.project || defaults.project.url === connectedSite) {
      intakeDefaults = defaults || null
      return win.loadURL(origin + '/local')
    }
    const response = await fetch(origin+'/api/jobs',{redirect:'error',headers:{Authorization:'Bearer '+token},signal:AbortSignal.timeout(2000)})
    if (!response.ok || (await response.json()).some(job => job.status === 'running')) throw Error('Finish or cancel the active local inspection before switching sites.')
    const worker = child
    await new Promise(resolve => {worker.once('close',resolve); worker.stdin.end()})
  }
  intakeDefaults = defaults || null
  return win.loadURL(setup)
})
ipcMain.handle('intake-defaults', event => {
  if (!trusted(event, setup) && !(origin && trusted(event, origin + '/local'))) throw Error('Unavailable')
  return intakeDefaults
})
ipcMain.handle('workshop-folder', async event => {
  if (!fromWorkshop(event)) throw Error('Unavailable')
  const result = await dialog.showOpenDialog(win, {properties:['openDirectory']})
  return result.filePaths[0] || ''
})
ipcMain.handle('workshop-diagnostics', event => {
  if (!fromWorkshop(event)) throw Error('Unavailable')
  const runtime = runtimeDir()
  const exists = fs.existsSync(path.join(runtime,'pitstop-runner','pitstop-runner.exe'))
  const browsers = path.join(runtime,'browsers')
  const chromium = fs.existsSync(browsers) && fs.readdirSync(browsers).some(name =>
    name.startsWith('chromium_headless_shell-') && ['chrome-win','chrome-win64'].some(dir =>
      fs.existsSync(path.join(browsers,name,dir,'headless_shell.exe'))))
  return [
    {name:'Local runner', ok:exists, detail:exists ? 'Bundled executable present' : 'Runner missing. Install the complete Windows candidate.'},
    {name:'Chromium', ok:chromium, detail:chromium ? 'Bundled headless browser present' : 'Browser missing. Install the complete Windows candidate.'},
  ]
})
function providerConfig(options) {
  if (!safeStorage.isEncryptionAvailable()) throw Error('Windows credential protection unavailable')
  const vault = path.join(app.getPath('userData'),'provider-key.bin')
  let saved = {}
  const configPath = path.join(app.getPath('userData'),'provider.json')
  if (fs.existsSync(configPath)) saved = JSON.parse(fs.readFileSync(configPath,'utf8'))
  const model = (options?.model || saved.model || process.env.PITSTOP_MODEL || '').trim()
  if (!/^[\w.:-]{1,120}$/.test(model)) throw Error('Enter a valid model ID')
  const key = options?.key || process.env.OPENAI_API_KEY ||
    (fs.existsSync(vault) ? safeStorage.decryptString(fs.readFileSync(vault)) : '')
  if (typeof key !== 'string' || !key.trim() || key.length > 2048) throw Error('Configure an OpenAI API key')
  const budget = Number(options?.budget ?? saved.budget ?? 512)
  if (!Number.isInteger(budget) || budget < 64 || budget > 512) throw Error('Choose an output limit between 64 and 512')
  return {vault,model,key,budget}
}
ipcMain.handle('provider-save', (event, options) => {
  if (!fromWorkshop(event)) throw Error('Unavailable')
  const {vault, model, key, budget} = providerConfig(options)
  fs.writeFileSync(vault,safeStorage.encryptString(key))
  fs.writeFileSync(path.join(app.getPath('userData'),'provider.json'),JSON.stringify({model,budget}))
})
ipcMain.handle('provider-test', async (event, options) => {
  if (!trusted(event, setup) && !fromWorkshop(event)) throw Error('Unavailable')
  try {
    const {model,key} = providerConfig(options)
    const response = await fetch('https://api.openai.com/v1/models/'+encodeURIComponent(model),{
      headers:{Authorization:'Bearer '+key},redirect:'error',signal:AbortSignal.timeout(8000)})
    return response.ok ? 'Model access verified.' : 'Model unavailable for this key (HTTP '+response.status+').'
  } catch {return 'Could not verify the model. Check the key, model ID and connection.'}
})
ipcMain.handle('start-local', async (event, raw, ai, options) => {
  if (!trusted(event, setup) || child) throw Error('Unavailable')
  const target = new URL(raw)
  if (target.protocol !== 'http:' || !['localhost','127.0.0.1','[::1]'].includes(target.hostname) || target.username || target.password || target.search || target.hash) throw Error('Invalid target')
  const runtime = app.isPackaged ? path.join(process.resourcesPath,'runtime') : path.join(__dirname,'runtime')
  connectedSite = target.href
  const environment = {...process.env}
  delete environment.OPENAI_API_KEY
  if (ai === true) {
    const {vault,model,key,budget} = providerConfig(options)
    fs.writeFileSync(vault,safeStorage.encryptString(key))
    environment.OPENAI_API_KEY = key
    environment.PITSTOP_MODEL = model
    environment.PITSTOP_OUTPUT_LIMIT = String(budget)
  }
  token = randomBytes(32).toString('hex')
  const worker = spawn(path.join(runtime,'pitstop-runner','pitstop-runner.exe'),
    ['serve','--desktop-parent','--port','0','--url',target.href,'--authorize-origin',target.origin,'--data',path.join(app.getPath('userData'),'runner'),...(ai===true?['--ai']:[])],
    {windowsHide:true, stdio:['pipe','pipe','ignore'],env:{...environment,PITSTOP_TOKEN:token,PLAYWRIGHT_BROWSERS_PATH:path.join(runtime,'browsers')}})
  child = worker
  worker.once('close', () => {
    if (child === worker) {child = undefined; origin = undefined; token = undefined}
    if (!closing && win && !win.isDestroyed()) void win.loadURL(setup)
    if (closing) app.quit()
  })
  const lines = createInterface({input:worker.stdout})
  try {
    origin = await new Promise((resolve,reject) => {
      const timer = setTimeout(()=>reject(Error('Startup timed out')),30000)
      worker.once('error', e=>{clearTimeout(timer);reject(e)})
      worker.once('close', ()=>{clearTimeout(timer);reject(Error('Runner closed'))})
      lines.on('line', line=>{
        const match = /^Garage: (http:\/\/127\.0\.0\.1:\d+)\/local$/.exec(line)
        if (match){clearTimeout(timer);resolve(match[1])}
      })
    })
    for (let i=0;i<50;i++) {
      const ready = await fetch(origin+'/api/config',{redirect:'error',headers:{Authorization:'Bearer '+token},signal:AbortSignal.timeout(500)}).catch(()=>null)
      if(ready?.ok){await win.loadURL(origin+'/local');return}
      await delay(100)
    }
    throw Error('Health check failed')
  } catch (e) {worker.stdin.end();throw e}
})
app.whenReady().then(async ()=>{
  previewFiles()
  win = new BrowserWindow({show:!process.argv.includes('--hidden-smoke'),width:1280,height:850,webPreferences:{sandbox:true,contextIsolation:true,nodeIntegration:false,preload:path.join(__dirname,'preload.cjs')}})
  win.webContents.setWindowOpenHandler(()=>({action:'deny'}))
  win.webContents.on('will-navigate',e=>e.preventDefault())
  session.defaultSession.setPermissionRequestHandler((_contents,_permission,reply)=>reply(false))
  session.defaultSession.webRequest.onHeadersReceived((details,reply)=>{
    const headers = {...details.responseHeaders}
    if(origin && details.url.startsWith(origin+'/')) headers['Content-Security-Policy'] = ["default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self' "+origin.replace('http:','ws:')+"; object-src 'none'; frame-src 'none'; base-uri 'none'"]
    reply({responseHeaders:headers})
  })
  await win.loadURL(preview)
})
app.on('window-all-closed',()=>app.quit())
app.on('before-quit',event=>{
  closing=true
  if(child){event.preventDefault();child.stdin.end()}
})
