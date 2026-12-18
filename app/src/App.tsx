import { useEffect, useState } from 'react'
import * as api from './api'
import { useApp } from './store'
import { EngineBanner, usePlayer } from './components/Panels'
import Glossary from './components/Glossary'
import Dashboard from './pages/Dashboard'
import Sources from './pages/Sources'
import Mind from './pages/Mind'
import Home from './pages/Home'
import Limits from './pages/Limits'
import Circuit from './pages/Circuit'
import Ledger from './pages/Ledger'
import Dating, { DATING_LABEL } from './pages/Dating'
import type { Layout } from './types'
import { THEMES, useTheme, type ThemeId } from './theme'

// The pages in the top bar, by their plain names (shared look, 2026-12-02); later rungs show as "soon" until built.
// Routing is by hash. Each page has its plain hash (#/overview, #/findings, #/limitations, #/parameters, #/references)
// and keeps its old one (#/, #/mind, #/limits, #/ledger/<key>, #/sources/<kind>/<key>), which citations and saved links use.
const PAGES = [
  ['home', 'Overview', 'overview', true], ['dashboard', 'Dashboard', 'dashboard', true], ['mind', 'Findings', 'findings', true],
  ['circuit', 'Circuit', 'circuit', true], ['limits', 'Limitations', 'limitations', true],
  ['ledger', 'Parameters', 'parameters', true], ['sources', 'References', 'references', true],
  ['dating', DATING_LABEL, 'dating', true],
  ['builder', 'Fly builder', 'builder', false],
] as const

export type Page = 'home' | 'dashboard' | 'sources' | 'mind' | 'limits' | 'circuit' | 'ledger' | 'dating'

const ROUTES: [string, Page][] = [
  ['overview', 'home'], ['dashboard', 'dashboard'], ['findings', 'mind'], ['mind', 'mind'], ['circuit', 'circuit'],
  ['limitations', 'limits'], ['limits', 'limits'], ['parameters', 'ledger'], ['ledger', 'ledger'],
  ['references', 'sources'], ['sources', 'sources'], ['dating', 'dating'],
]

export function pageOf(hash: string): Page {
  for (const [h, p] of ROUTES) if (hash === `#/${h}` || hash.startsWith(`#/${h}/`)) return p
  return 'home'
}

function useHash(): string {
  const [hash, setHash] = useState(window.location.hash)
  useEffect(() => {
    const on = () => setHash(window.location.hash)
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
  }, [])
  return hash
}

export default function App() {
  const [layout, setLayout] = useState<Layout | null>(null)
  const refresh = useApp((s) => s.refresh)
  const { id: theme, setTheme } = useTheme()
  const hash = useHash()
  const page = pageOf(hash)
  const glossary = useApp((s) => s.glossary.open)
  const toggleGlossary = useApp((s) => s.toggleGlossary)
  usePlayer()
  useEffect(() => {
    let have = false
    const load = () => { if (!have) api.getLayout().then((l) => { have = true; setLayout(l) }).catch(() => undefined) }
    refresh()
    load()
    const t = setInterval(() => { refresh(); load() }, 4000)   // retries the layout until the server is up
    return () => clearInterval(t)
  }, [refresh])
  return (
    <div className={`app-root${page === 'dashboard' || page === 'dating' ? ' fit' : ''}`}>
      <div className="nav">
        <span className="logo">Carcass</span>
        <span className="small muted tagline">Courting decision on MaleCNS</span>
        <span style={{ flex: 1 }} />
        {PAGES.map(([id, label, hash, built]) => (
          <a key={id} className={id === page ? 'active' : ''}
            href={built ? `#/${hash}` : undefined}
            style={built ? undefined : { opacity: 0.45, cursor: 'default' }}>{label}{built}</a>
        ))}
        <button type="button" className="nav-btn" aria-pressed={glossary} onClick={toggleGlossary}>Glossary</button>
        <select className="theme-pick" value={theme} aria-label="page style"
          onChange={(e) => setTheme(e.target.value as ThemeId)}>
          {Object.entries(THEMES).map(([id, t]) => <option key={id} value={id}>{t.label}</option>)}
        </select>
      </div>
      {page !== 'dating' && <div className="banner-slot"><EngineBanner /></div>}
      {glossary && <Glossary />}
      {page === 'sources' ? <Sources hash={hash} /> : page === 'mind' ? <Mind /> : page === 'home' ? <Home />
        : page === 'limits' ? <Limits hash={hash} /> : page === 'circuit' ? <Circuit layout={layout} />
          
          : page === 'ledger' ? <Ledger hash={hash} /> : page === 'dating' ? <Dating layout={layout} /> : <Dashboard layout={layout} />}
    </div>
  )
}
