document.querySelector('#preview').addEventListener('click', () => window.pitstopDesktop.preview())
document.querySelector('form').addEventListener('submit', async event => {
  event.preventDefault()
  const button = document.querySelector('button')
  const status = document.querySelector('[role=status]')
  button.disabled = true
  status.textContent = 'Starting local runner…'
  try { await window.pitstopDesktop.start(document.querySelector('input').value,document.querySelector('#ai').checked) }
  catch { status.textContent = 'Could not open the garage. Check the loopback URL and bundled runtime, then retry.' }
  finally { button.disabled = false }
})
