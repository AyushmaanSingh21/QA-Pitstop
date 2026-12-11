window.pitstopDesktop.defaults().then(defaults => {
  if (defaults?.project?.url) document.querySelector('#target').value = defaults.project.url
})
document.querySelector('#preview').addEventListener('click', () => window.pitstopDesktop.preview())
function options() {
  return {model:document.querySelector('#model').value.trim(),key:document.querySelector('#key').value.trim(),budget:document.querySelector('#budget').valueAsNumber}
}
document.querySelector('#ai').addEventListener('change', event => {
  const panel=document.querySelector('#provider-settings')
  panel.hidden=panel.disabled=!event.target.checked
})
document.querySelector('#test-provider').addEventListener('click', async event => {
  const button = event.currentTarget
  button.disabled=true
  try { document.querySelector('[role=status]').textContent=await window.pitstopDesktop.testProvider(options()) }
  finally {button.disabled=false}
})
document.querySelector('form').addEventListener('submit', async event => {
  event.preventDefault()
  const button = document.querySelector('button[type=submit]')
  const status = document.querySelector('[role=status]')
  button.disabled = true
  status.textContent = 'Starting local runner…'
  try { await window.pitstopDesktop.start(document.querySelector('#target').value,document.querySelector('#ai').checked,options()) }
  catch { status.textContent = 'Could not open the garage. Check the loopback URL and bundled runtime, then retry.' }
  finally { button.disabled = false }
})
