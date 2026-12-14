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
    if (!/^\/(?:index\.html|flag\.svg|favicon\.ico|icon-(?:16|32|64|256|512)\.png|(?:assets|art|evidence)\/[\w./-]+)$/.test(asset) || asset.split('/').includes('..')) return new Response(null, {status:404})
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
  return chooseProject()
})
ipcMain.handle('workshop-diagnostics', event => {
  if (!fromWorkshop(event)) throw Error('Unavailable')
  const runtime = runtimeDir()
  const source = !app.isPackaged && runnerPath().prefix.length > 0
  const exists = source || fs.existsSync(path.join(runtime,'pitstop-runner','pitstop-runner.exe'))
  const browsers = path.join(runtime,'browsers')
  const chromium = fs.existsSync(browsers) && fs.readdirSync(browsers).some(name =>
    name.startsWith('chromium_headless_shell-') && ['chrome-win','chrome-win64'].some(dir =>
      fs.existsSync(path.join(browsers,name,dir,'headless_shell.exe'))))
  return [
    {name:'Local runner', ok:exists, detail:source ? 'Running from the source checkout' : exists ? 'Bundled executable present' : 'Runner missing. Install the complete Windows candidate.'},
    {name:'Chromium', ok:chromium || source, detail:source ? 'Using the Playwright browsers installed for development' : chromium ? 'Bundled headless browser present' : 'Browser missing. Install the complete Windows candidate.'},
  ]
})
// Bring-your-own-key crew settings. Keys live only in Windows-encrypted files under userData and are
// handed to the runner through its environment; they never reach the renderer again.
const PROVIDERS = ['gemini', 'openai', 'anthropic', 'openrouter', 'ollama', 'openai_compatible']
const KEYLESS = new Set(['ollama', 'openai_compatible'])
const KEY_VARIABLES = ['OPENAI_API_KEY', 'GEMINI_API_KEY', 'GOOGLE_API_KEY', 'ANTHROPIC_API_KEY', 'OPENROUTER_API_KEY',
  'PITSTOP_API_KEY', 'PITSTOP_PROVIDER', 'PITSTOP_MODEL', 'PITSTOP_CHIEF_MODEL', 'PITSTOP_BASE_URL']
const settingDefaults = { provider: 'gemini', model: 'gemini-2.5-flash', baseUrl: '', project: '', crew: false, full: true }
const settingsFile = () => path.join(app.getPath('userData'), 'settings.json')
const keyFile = provider => path.join(app.getPath('userData'), 'keys', provider + '.bin')
function validSettings(raw) {
  const value = { ...settingDefaults, ...(raw && typeof raw === 'object' ? raw : {}) }
  if (!PROVIDERS.includes(value.provider)) throw Error('Unknown provider')
  if (typeof value.model !== 'string' || !/^[\w.:/@+-]{0,120}$/.test(value.model)) throw Error('Invalid model name')
  if (typeof value.baseUrl !== 'string' || value.baseUrl.length > 300) throw Error('Invalid base URL')
  if (value.baseUrl) {
    const url = new URL(value.baseUrl)
    if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password) throw Error('Invalid base URL')
  }
  if (typeof value.project !== 'string' || (value.project && !(path.isAbsolute(value.project) && fs.existsSync(value.project) && fs.statSync(value.project).isDirectory()))) throw Error('Project folder not found')
  return { provider: value.provider, model: value.model, baseUrl: value.baseUrl.replace(/\/+$/, ''), project: value.project, crew: value.crew === true, full: value.full !== false }
}
function readSettings() {
  try { return validSettings(JSON.parse(fs.readFileSync(settingsFile(), 'utf8'))) } catch { return { ...settingDefaults } }
}
function readKey(provider) {
  try { return safeStorage.isEncryptionAvailable() ? safeStorage.decryptString(fs.readFileSync(keyFile(provider))) : '' } catch { return '' }
}
function runnerPath() {
  const runtime = runtimeDir()
  const executable = path.join(runtime, 'pitstop-runner', 'pitstop-runner.exe')
  const source = path.resolve(__dirname, '..', '.venv', 'Scripts', 'python.exe')
  // Development checkout without a built runtime: run the runner from source with the project's Python
  // and the Playwright browsers it already installed.
  if (!app.isPackaged && !fs.existsSync(executable) && fs.existsSync(source))
    return { command: source, prefix: ['-m', 'pitstop'], cwd: path.resolve(__dirname, '..'), browsers: {} }
  return { command: executable, prefix: [], cwd: undefined, browsers: { PLAYWRIGHT_BROWSERS_PATH: path.join(runtime, 'browsers') } }
}
function runnerEnvironment(settings, crew) {
  const environment = { ...process.env }
  for (const name of KEY_VARIABLES) delete environment[name]
  if (!crew) return environment
  if (!settings.model) throw Error('Choose a model for the AI crew')
  const key = readKey(settings.provider)
  if (!key && !KEYLESS.has(settings.provider)) throw Error('Save an API key for ' + settings.provider + ' first')
  if (settings.provider === 'openai_compatible' && !settings.baseUrl) throw Error('Enter the base URL of your OpenAI-compatible server')
  return { ...environment, PITSTOP_PROVIDER: settings.provider, PITSTOP_MODEL: settings.model,
    ...(key ? { PITSTOP_API_KEY: key } : {}), ...(settings.baseUrl ? { PITSTOP_BASE_URL: settings.baseUrl } : {}) }
}
async function chooseProject() {
  const result = await dialog.showOpenDialog(win, { title: 'Choose your project folder (PitStop only reads it)', properties: ['openDirectory'] })
  return result.canceled ? '' : result.filePaths[0] || ''
}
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
ipcMain.handle('settings-get', event => {
  if (!trusted(event, setup) && !fromWorkshop(event)) throw Error('Unavailable')
  return { ...readSettings(), encryption: safeStorage.isEncryptionAvailable(),
    savedKeys: Object.fromEntries(PROVIDERS.map(provider => [provider, fs.existsSync(keyFile(provider))])) }
})
ipcMain.handle('settings-save', (event, raw, key) => {
  if (!trusted(event, setup) && !fromWorkshop(event)) throw Error('Unavailable')
  const settings = validSettings(raw)
  fs.mkdirSync(app.getPath('userData'), { recursive: true })
  fs.writeFileSync(settingsFile(), JSON.stringify(settings, null, 2))
  if (typeof key === 'string' && key.trim()) {
    if (!safeStorage.isEncryptionAvailable()) throw Error('Windows credential encryption is unavailable')
    if (key.trim().length > 400 || /\s/.test(key.trim())) throw Error('That does not look like an API key')
    fs.mkdirSync(path.dirname(keyFile(settings.provider)), { recursive: true })
    fs.writeFileSync(keyFile(settings.provider), safeStorage.encryptString(key.trim()))
  }
  return true
})
ipcMain.handle('settings-forget-key', (event, provider) => {
  if ((!trusted(event, setup) && !fromWorkshop(event)) || !PROVIDERS.includes(provider)) throw Error('Unavailable')
  fs.rmSync(keyFile(provider), { force: true })
  return true
})
ipcMain.handle('pick-project', async event => {
  if (!trusted(event, setup) && !fromWorkshop(event)) throw Error('Unavailable')
  return chooseProject()
})
ipcMain.handle('test-crew', async event => {
  if (!trusted(event, setup) && !fromWorkshop(event)) throw Error('Unavailable')
  const settings = readSettings()
  let environment
  try { environment = runnerEnvironment(settings, true) } catch (error) { return { ok: false, error: error.message } }
  const runner = runnerPath()
  return await new Promise(resolve => {
    const check = spawn(runner.command, [...runner.prefix, 'crew-check'], { windowsHide: true, cwd: runner.cwd,
      stdio: ['ignore', 'pipe', 'ignore'], env: { ...environment, ...runner.browsers } })
    let output = ''
    const timer = setTimeout(() => { check.kill(); resolve({ ok: false, error: 'The provider did not answer within 60 seconds' }) }, 60000)
    check.stdout.on('data', chunk => { output += chunk })
    check.once('error', () => { clearTimeout(timer); resolve({ ok: false, error: 'The bundled runner is unavailable' }) })
    check.once('close', () => {
      clearTimeout(timer)
      try {
        const result = JSON.parse(output.trim().split('\n').pop())
        resolve({ ok: result.ok === true, error: typeof result.error === 'string' ? result.error : undefined,
          tool_calling: result.tool_calling === true, provider: result.provider, model: result.model })
      } catch { resolve({ ok: false, error: 'The runner returned no answer' }) }
    })
  })
})
ipcMain.handle('start-local', async (event, raw, ai, options) => {
  if (!trusted(event, setup) || child) throw Error('Unavailable')
  const target = new URL(raw)
  if (target.protocol !== 'http:' || !['localhost','127.0.0.1','[::1]'].includes(target.hostname) || target.username || target.password || target.search || target.hash) throw Error('Invalid target')
  const runner = runnerPath()
  const settings = readSettings()
  const crew = options?.crew === true, full = crew || options?.full === true
  const project = options?.project === true && settings.project ? settings.project : ''
  const environment = runnerEnvironment(settings, crew)
  connectedSite = target.href
  delete environment.OPENAI_API_KEY
  if (ai === true) {
    const {vault,model,key,budget} = providerConfig(options)
    fs.writeFileSync(vault,safeStorage.encryptString(key))
    environment.OPENAI_API_KEY = key
    environment.PITSTOP_MODEL = model
    environment.PITSTOP_OUTPUT_LIMIT = String(budget)
  }
  token = randomBytes(32).toString('hex')
  const worker = spawn(runner.command,
    [...runner.prefix,'serve','--desktop-parent','--port','0','--url',target.href,'--authorize-origin',target.origin,'--data',path.join(app.getPath('userData'),'runner'),
      ...(ai===true?['--ai']:[]),...(full?['--full']:[]),...(crew?['--crew']:[]),...(project?['--project',project]:[])],
    {windowsHide:true, cwd:runner.cwd, stdio:['pipe','pipe','ignore'],env:{...environment,PITSTOP_TOKEN:token,...runner.browsers}})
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
  win = new BrowserWindow({show:!process.argv.includes('--hidden-smoke'),width:1280,height:850,icon:path.join(__dirname,'icons','icon.ico'),webPreferences:{sandbox:true,contextIsolation:true,nodeIntegration:false,preload:path.join(__dirname,'preload.cjs')}})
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
