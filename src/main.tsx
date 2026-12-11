import { createRoot } from 'react-dom/client'
import '@fontsource/barlow/latin-400.css'
import '@fontsource/barlow/latin-500.css'
import '@fontsource/barlow/latin-600.css'
import '@fontsource/barlow/latin-700.css'
import '@fontsource/silkscreen/latin-400.css'
import '@fontsource/ibm-plex-mono/latin-500.css'
import './style.css'
import './station/station.css'
import App from './App'
const root = createRoot(document.getElementById('root')!)
if (location.pathname === '/local') {
  void import('./ui/LocalGarage').then(({ default: LocalGarage }) => root.render(<LocalGarage />))
} else {
  root.render(<App />)
}
