import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
// Fonts bundled with the app so it runs offline (DEC-054): Inter and IBM Plex Sans for
// the Instrument style, IBM Plex Serif for Journal body text, IBM Plex Mono for names and numbers in both.
import '@fontsource/inter/400.css'
import '@fontsource/inter/600.css'
import '@fontsource/ibm-plex-sans/500.css'
import '@fontsource/ibm-plex-sans/600.css'
import '@fontsource/ibm-plex-serif/400.css'
import '@fontsource/ibm-plex-serif/400-italic.css'
import '@fontsource/ibm-plex-serif/600.css'
import '@fontsource/ibm-plex-mono/400.css'
import '@fontsource/ibm-plex-mono/600.css'
import './theme.css'
import App from './App.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
