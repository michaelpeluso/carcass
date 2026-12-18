// The Sources page (DEC-047): every source as the project lists it. Papers from ledger/literature.yaml (linking to
// the DOI), model numbers from ledger/params.yaml (linking to their source papers), saved result files (linking to
// their raw rows) and this session's run manifest (linking to its JSON). #/sources/<kind>/<key> scrolls to an entry
// and highlights it.
import { useEffect, useMemo, useState } from 'react'
import * as api from '../api'
import { CiteText, LedgerRef } from '../components/Cite'
import { PageHead, Rail, Sec, useActiveSection } from '../components/Page'
import { Glossed, NoGloss } from '../components/Term'
import { anchorId, CLAIMS } from '../sources'
import { useApp } from '../store'
import type { RunManifest } from '../types'

export function parseSourcesHash(hash: string): { kind: string; key: string } | null {
  const m = hash.match(/^#\/sources\/([^/]+)(?:\/(.+))?$/)
  return m ? { kind: m[1], key: m[2] ? decodeURIComponent(m[2]) : '' } : null
}

const SECS: [string, string][] = [['src-fiction', 'Made up for the app'], ['src-refs', 'References'],
  ['src-ledger', 'Model numbers'], ['src-results', 'Saved results'], ['src-run', 'This session’s run']]

const fmt = (v: unknown) => (typeof v === 'string' ? v : JSON.stringify(v))

function Run({ name, highlight }: { name: string; highlight: boolean }) {
  const [m, setM] = useState<RunManifest | null>(null)
  const [err, setErr] = useState<string | null>(null)
  useEffect(() => {
    if (!name) return
    api.getManifest(name).then(setM).catch((e) => setErr(String(e)))
  }, [name])
  if (!name) return <p className="muted small">No live run has been made this session. Press Meet on the dashboard to start one.</p>
  return (
    <div id={anchorId('run', name)} className={`src-entry${highlight ? ' hl' : ''}`}>
      <span className="mono">{name}</span> <a href={`/api/manifest/${encodeURIComponent(name)}`} target="_blank" rel="noreferrer">raw data</a>
      {err && <div className="muted small">{err}</div>}
      {m && (
        <div className="ieee-meta">
          <div>A {m.kind} run with seeds {m.seeds.join(', ')} on the {m.engine} engine at {m.time}, using model file
            {' '}{m.model_file} and readout {m.readout}.</div>
          <div>Conditions {m.conditions.length ? m.conditions.join(', ') : 'none'}</div>
          <div>Model numbers used {Object.entries(m.ledger).map(([k, v], i) => (
            <span key={k}>{i ? ', ' : ''}<LedgerRef name={k} /> = {fmt(v)}</span>))}</div>
        </div>
      )}
    </div>
  )
}

export default function Sources({ hash }: { hash: string }) {
  const active = useActiveSection('.sec')
  const { literature, ledger, saved, result } = useApp()
  const target = parseSourcesHash(hash)
  const files = useMemo(() => {
    const n = new Map<string, number>()
    for (const r of saved) n.set(r.file, (n.get(r.file) ?? 0) + 1)
    return [...n.entries()].sort()
  }, [saved])
  const [summaries, setSummaries] = useState<Record<string, string>>({})
  useEffect(() => { api.getSummaries().then(setSummaries).catch(() => undefined) }, [])
  const isHl = (kind: string, key: string) => target?.kind === kind && target.key === key
  const runName = target?.kind === 'run' && target.key ? target.key : (result?.manifest.split(/[\\/]/).pop() ?? '')
  useEffect(() => {
    if (!target?.key) return
    const el = document.getElementById(anchorId(target.kind, target.key))
    if (el && typeof el.scrollIntoView === 'function') el.scrollIntoView({ block: 'center' })
  }, [target?.kind, target?.key, literature, ledger, saved, summaries])
  return (
    <div className="page sources src-page">
      <Rail label="Contents" active={active} items={SECS.map(([id, title], i) => ({ id, k: String(i + 1), title }))} />
      <main><Glossed>
      <PageHead kicker="References" title="Sources and references" summary={<p>This page lists every source the app cites, as the project records it. Papers are
        numbered in IEEE style, and each number matches the bracketed citations used throughout the app. Each reference
        links to its DOI and names what the study uses it for, while model numbers link to the papers they come from and
        results link to their raw rows.</p>} />

      <Sec id="src-fiction" n="1" title={SECS[0][1]}>
        <p className={`src-entry${target?.kind === 'fiction' ? ' hl' : ''}`}>The female profiles (names, ages and bios), the drawn fly on the phone and the body drawing are fiction. Only
          each profile’s cue set comes from the study, which determines the sensory cells her cues drive and the rates at
          which they are driven. The profiles and cue rates are listed in the ledger.</p>
      </Sec>

      <Sec id="src-refs" n="2" title={SECS[1][1]}>
        <NoGloss><ol className="ieee-list">
          {Object.entries(literature).map(([key, p], i) => {
            const claims = CLAIMS.filter((c) => c.paper === key)
            return (
              <li key={key} id={anchorId('paper', key)} className={`src-entry${isHl('paper', key) ? ' hl' : ''}`}>
                <span className="ieee-n">[{i + 1}]</span>
                <div className="ieee-body">
                  <div className="ieee-ref">{p.ieee
                    ? <>{p.ieee.authors}, “{p.ieee.title}{/[?!]$/.test(p.ieee.title) ? '' : ','}” <i>{p.ieee.venue}</i>{p.ieee.details}</>
                    : p.citation}{' '}
                    {p.url ? <a href={p.url} target="_blank" rel="noreferrer">doi: {p.doi}</a> : <span className="muted">No DOI.</span>}</div>
                  {p.used_for && <div className="ieee-meta"><span className="ieee-label">Used for</span> {p.used_for}</div>}
                  {claims.length > 0 && <ul className="ieee-claims">{claims.map((c) => (
                    <li key={c.id}><CiteText text={c.text} /> <span className="muted">({c.where}, checked {c.checked})</span></li>
                  ))}</ul>}
                </div>
              </li>
            )
          })}
        </ol></NoGloss>
      </Sec>

      <Sec id="src-ledger" n="3" title={SECS[2][1]}>
        <p>Every model number, with its value, its kind and its source papers, is listed on its own page,{' '}
          <a href="#/parameters">the Parameters page</a>.</p>
      </Sec>

      <Sec id="src-results" n="4" title={SECS[3][1]}>
        {files.map(([file, n]) => (
          <div key={file} id={anchorId('result', file)} className={`src-entry${isHl('result', file) ? ' hl' : ''}`}>
            <span className="mono">{file}</span> <span className="muted">{n} saved cells</span>{' '}
            <a href={`/api/saved?file=${encodeURIComponent(file)}`} target="_blank" rel="noreferrer">raw data</a>
          </div>
        ))}
        {Object.entries(summaries).sort().map(([key, path]) => (
          <div key={key} id={anchorId('result', key)} className={`src-entry${isHl('result', key) ? ' hl' : ''}`}>
            <span className="mono">{key}</span> <span className="muted mono">{path}</span>{' '}
            <a href={`/api/summary/${encodeURIComponent(key)}`} target="_blank" rel="noreferrer">summary file</a>
          </div>
        ))}
      </Sec>

      <Sec id="src-run" n="5" title={SECS[4][1]}>
        <Run name={runName} highlight={target?.kind === 'run'} />
      </Sec>
      </Glossed></main>
    </div>
  )
}
