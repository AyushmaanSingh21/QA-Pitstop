const { contextBridge, ipcRenderer } = require('electron')
contextBridge.exposeInMainWorld('pitstopDesktop', {
  start: (url, ai, options) => ipcRenderer.invoke('start-local', url, ai, options),
  testProvider: options => ipcRenderer.invoke('provider-test', options),
  saveProvider: options => ipcRenderer.invoke('provider-save', options),
  token: () => ipcRenderer.invoke('runner-token'),
  preview: () => ipcRenderer.invoke('preview-floor'),
  intake: defaults => ipcRenderer.invoke('service-intake', defaults),
  defaults: () => ipcRenderer.invoke('intake-defaults'),
  home: () => ipcRenderer.invoke('workshop-home'),
  folder: () => ipcRenderer.invoke('workshop-folder'),
  diagnostics: () => ipcRenderer.invoke('workshop-diagnostics'),
  settings: () => ipcRenderer.invoke('settings-get'),
  saveSettings: (settings, key) => ipcRenderer.invoke('settings-save', settings, key),
  forgetKey: provider => ipcRenderer.invoke('settings-forget-key', provider),
  pickProject: () => ipcRenderer.invoke('pick-project'),
  testCrew: () => ipcRenderer.invoke('test-crew'),
})
