const path = require('node:path')
module.exports = {
  packagerConfig: {
    asar: true,
    extraResource: [path.resolve(__dirname, 'runtime')],
    ignore: [/^\/runtime($|\/)/, /^\/out($|\/)/, /^\/build-runtime\.ps1$/],
  },
  makers: [{ name: '@electron-forge/maker-squirrel', config: { name: 'PitStopQA' } }],
}
