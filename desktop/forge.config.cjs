const path = require('node:path')
module.exports = {
  packagerConfig: {
    asar: true,
    electronZipDir: process.env.PITSTOP_ELECTRON_ZIP_DIR,
    extraResource: [path.resolve(__dirname, 'runtime')],
    ignore: [/^\/build($|\/)/, /^\/runtime($|\/)/, /^\/out($|\/)/, /^\/build-runtime\.ps1$/],
  },
  makers: [{ name: '@electron-forge/maker-squirrel', config: { name: 'PitStopQA' } }],
}
