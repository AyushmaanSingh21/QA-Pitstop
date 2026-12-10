const { contextBridge, ipcRenderer } = require('electron')
contextBridge.exposeInMainWorld('pitstopDesktop', {
  start: (url, ai) => ipcRenderer.invoke('start-local', url, ai),
  token: () => ipcRenderer.invoke('runner-token'),
  preview: () => ipcRenderer.invoke('preview-floor'),
  intake: () => ipcRenderer.invoke('service-intake'),
})
