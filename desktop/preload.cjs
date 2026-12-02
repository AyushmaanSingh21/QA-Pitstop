const { contextBridge, ipcRenderer } = require('electron')
contextBridge.exposeInMainWorld('pitstopDesktop', {
  start: (url, ai) => ipcRenderer.invoke('start-local', url, ai),
  token: () => ipcRenderer.invoke('runner-token'),
})
