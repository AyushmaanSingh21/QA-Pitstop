import { cpSync } from 'node:fs'

// Only product assets belong in the web build and frozen desktop runtime.
for (const asset of ['art', 'evidence', 'flag.svg']) {
  cpSync(new URL('../public/' + asset, import.meta.url), new URL('../dist/' + asset, import.meta.url), {recursive: true})
}
