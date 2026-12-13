const desktop = window.pitstopDesktop
const $ = selector => document.querySelector(selector)
const MODELS = {
  gemini: ['gemini-2.5-flash', 'gemini-2.5-pro', 'gemini-2.5-flash-lite'],
  openai: ['gpt-5-mini', 'gpt-5', 'gpt-4.1-mini'],
  anthropic: ['claude-sonnet-5-5', 'claude-haiku-5-5', 'claude-opus-5-5'],
  openrouter: ['google/gemini-2.5-flash', 'openai/gpt-5-mini'],
  ollama: ['qwen3', 'llama3.1'],
  openai_compatible: [],
}
const KEY_HELP = {
  gemini: 'Create one at aistudio.google.com/apikey. A Google AI Pro subscription does not include API credit; the free tier works for local testing.',
  openai: 'Create one at platform.openai.com/api-keys. ChatGPT Plus does not include API credit.',
  anthropic: 'Create one at console.anthropic.com.',
  openrouter: 'Create one at openrouter.ai/keys.',
  ollama: 'No key needed. Start Ollama and pull a model that supports tool calling.',
  openai_compatible: 'Only if your server needs one.',
}
let state = { provider: 'gemini', model: '', baseUrl: '', project: '', crew: false, full: true, savedKeys: {}, encryption: true }
const message = error => String(error && error.message || error).replace(/^Error invoking remote method '[^']+': (Error: )?/, '')

function render() {
  $('#provider').value = state.provider
  $('#models').replaceChildren(...MODELS[state.provider].map(model => Object.assign(document.createElement('option'), { value: model })))
  $('#model').placeholder = MODELS[state.provider][0] || 'model name'
  const saved = state.savedKeys[state.provider]
  $('#key').placeholder = saved ? 'Saved with Windows encryption. Leave blank to keep it.' : 'Paste your API key'
  $('#key-hint').textContent = KEY_HELP[state.provider] + (state.encryption ? '' : ' Windows encryption is unavailable, so keys cannot be saved.')
  $('#forget').hidden = !saved
  $('#project-path').textContent = state.project || 'None chosen'
  $('#clear').hidden = !state.project
  summarize()
}
// The side panel restates what Connect will do, so nothing about this connection is hidden in a closed section.
function summarize() {
  const set = (id, text, off, mono) => {
    const cell = $(id)
    cell.textContent = text
    cell.className = (off ? 'off' : '') + (mono ? ' mono' : '')
  }
  const target = $('#target').value.trim()
  set('#sum-target', target || 'Not entered', !target, !!target)
  set('#sum-checks', $('#crew').checked || $('#full').checked ? 'Full check-up · about 40 checks' : 'Quick layout check', false)
  set('#sum-project', state.project ? state.project.split(/[\\/]/).filter(Boolean).pop() + ' · read only' : 'None', !state.project)
  const model = $('#model').value.trim() || MODELS[$('#provider').value][0] || ''
  const keyed = state.savedKeys[$('#provider').value] || KEYLESS.has($('#provider').value) || $('#key').value.trim()
  set('#sum-crew', $('#crew').checked ? $('#provider').selectedOptions[0].textContent.split(' (')[0] + ' · ' + model + (keyed ? '' : ' · key needed') : 'Off', !$('#crew').checked)
}
const KEYLESS = new Set(['ollama', 'openai_compatible'])
for (const id of ['#target', '#model', '#key']) $(id).addEventListener('input', summarize)
for (const id of ['#full', '#crew']) $(id).addEventListener('change', summarize)
$('#crew').addEventListener('change', () => { if ($('#crew').checked && !state.savedKeys[$('#provider').value] && !KEYLESS.has($('#provider').value)) $('#crew-settings').open = true })
function current() {
  return { provider: $('#provider').value, model: $('#model').value.trim(), baseUrl: $('#base').value.trim(),
    project: state.project, crew: $('#crew').checked, full: $('#full').checked }
}
async function save() {
  const key = $('#key').value
  await desktop.saveSettings(current(), key)
  $('#key').value = ''
  Object.assign(state, await desktop.settings())
  render()
}
async function load() {
  Object.assign(state, await desktop.settings())
  $('#model').value = state.model
  $('#base').value = state.baseUrl
  $('#crew').checked = state.crew
  $('#full').checked = state.full
  render()
}
$('#provider').addEventListener('change', () => {
  state.provider = $('#provider').value
  $('#model').value = MODELS[state.provider][0] || ''
  render()
})
$('#pick').addEventListener('click', async () => {
  const folder = await desktop.pickProject()
  if (folder) { state.project = folder; render() }
})
$('#clear').addEventListener('click', () => { state.project = ''; render() })
$('#save').addEventListener('click', async () => {
  try { await save(); $('#crew-status').textContent = 'Saved.' }
  catch (error) { $('#crew-status').textContent = message(error) }
})
$('#forget').addEventListener('click', async () => {
  await desktop.forgetKey(state.provider)
  Object.assign(state, await desktop.settings())
  render()
  $('#crew-status').textContent = 'Key removed from this computer.'
})
$('#test').addEventListener('click', async () => {
  const status = $('#crew-status')
  try {
    await save()
    status.textContent = 'Asking ' + state.provider + '…'
    const result = await desktop.testCrew()
    status.textContent = result.ok
      ? (result.tool_calling ? 'Connected. ' + result.model + ' can call tools, so the crew will work.'
        : 'Connected, but ' + result.model + ' did not call the test tool. Pick a model with function calling.')
      : 'Not connected: ' + result.error
  } catch (error) { status.textContent = message(error) }
})
$('#preview').addEventListener('click', () => desktop.preview())
// Optional hosted planning for the Crew Chief (OpenAI), kept separate from the bring-your-own-key crew.
function planner() {
  return { model: $('#planner-model').value.trim(), key: $('#planner-key').value.trim(), budget: $('#planner-budget').valueAsNumber }
}
$('#ai').addEventListener('change', event => {
  const panel = $('#provider-settings')
  panel.hidden = panel.disabled = !event.target.checked
})
$('#test-provider').addEventListener('click', async event => {
  const button = event.currentTarget
  button.disabled = true
  try { $('#status').textContent = await desktop.testProvider(planner()) }
  finally { button.disabled = false }
})
document.querySelector('form').addEventListener('submit', async event => {
  event.preventDefault()
  const button = $('#connect')
  const status = $('#status')
  button.disabled = true
  status.textContent = 'Starting local runner…'
  try {
    await save()
    await desktop.start($('#target').value, $('#ai').checked,
      { ...planner(), full: $('#full').checked, crew: $('#crew').checked, project: !!state.project })
  } catch (error) {
    const reason = message(error)
    status.textContent = reason && reason !== 'Unavailable' && !/^Runner closed|Startup timed out|Health check/.test(reason)
      ? reason : 'Could not open the garage. Check the loopback URL and bundled runtime, then retry.'
  } finally { button.disabled = false }
})
// Load saved settings first, then the workshop's site address and folder for this connection.
void load().catch(() => { $('#crew-status').textContent = 'Settings could not be loaded.' })
  .then(() => desktop.defaults()).then(defaults => {
    if (defaults?.project?.url) { $('#target').value = defaults.project.url; summarize() }
    // Offer the workshop's folder; it is granted only if the owner leaves it chosen and connects.
    if (!state.project && typeof defaults?.folder === 'string' && defaults.folder) { state.project = defaults.folder; render() }
  }).catch(() => {})
