const { contextBridge, ipcRenderer } = require('electron')
contextBridge.exposeInMainWorld('pitstopDesktop', {
  start: (url, options) => ipcRenderer.invoke('start-local', url, options),
  token: () => ipcRenderer.invoke('runner-token'),
  preview: () => ipcRenderer.invoke('preview-floor'),
  intake: () => ipcRenderer.invoke('service-intake'),
  settings: () => ipcRenderer.invoke('settings-get'),
  saveSettings: (settings, key) => ipcRenderer.invoke('settings-save', settings, key),
  forgetKey: provider => ipcRenderer.invoke('settings-forget-key', provider),
  pickProject: () => ipcRenderer.invoke('pick-project'),
  testCrew: () => ipcRenderer.invoke('test-crew'),
})
