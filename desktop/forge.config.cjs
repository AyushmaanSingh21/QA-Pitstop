const path = require('node:path')
module.exports = {
  packagerConfig: {
    asar: true,
    icon: path.resolve(__dirname, 'icons', 'icon'),
    electronZipDir: process.env.PITSTOP_ELECTRON_ZIP_DIR,
    extraResource: [path.resolve(__dirname, 'runtime')],
    ignore: [/^\/build($|\/)/, /^\/runtime($|\/)/, /^\/out($|\/)/, /^\/build-runtime\.ps1$/],
  },
  makers: [{ name: '@electron-forge/maker-squirrel', config: { name: 'PitStopQA', setupIcon: path.resolve(__dirname, 'icons', 'icon.ico') } }],
}
