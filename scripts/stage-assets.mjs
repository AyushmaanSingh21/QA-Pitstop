import { cpSync } from 'node:fs'

// Only product assets belong in the web build and frozen desktop runtime.
for (const asset of ['art', 'evidence', 'flag.svg', 'favicon.ico', 'icon.ico', 'icon-16.png', 'icon-32.png', 'icon-64.png', 'icon-256.png', 'icon-512.png']) {
  cpSync(new URL('../public/' + asset, import.meta.url), new URL('../dist/' + asset, import.meta.url), {recursive: true})
}
