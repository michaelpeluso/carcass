// The Ledger page (round 11; 2026-11-29: "much clearer, its own page"): every model number in
// ledger/params.yaml, grouped by what it controls, plain description first and the key second, its value and unit,
// what kind of number it is (from a paper, a declared sweep, fitted to a fly result, or an app setting), its source
// papers and its scaffold. Every field comes from GET /api/ledger; #/ledger/<key> scrolls to and highlights a row.
import { useEffect, useMemo, useState } from 'react'
import { Cite } from '../components/Cite'
import { PageHead, Rail, Sec, useActiveSection } from '../components/Page'
import { Glossed, NoGloss } from '../components/Term'
import { HoverTip } from '../components/Tip'
import { findTerm } from '../glossary'
import { useApp } from '../store'
import type { LedgerRow } from '../types'

// Each ledger group's heading (its scientific name) and the plain line shown beside it as its tag, in reading order
// (from each group's entries; checked 2026-11-29). 2026-12-04: scientific name as heading, plain line as tag.
export const LEDGER_GROUPS: [string, string, string][] = [
  ['lif', 'Leaky integrate-and-fire constants', 'How each neuron fires'],
  ['malecns_calibration', 'MaleCNS synapse weight', 'Strength of one synapse'],
  ['signs', 'Transmitter sign rules', 'Which synapses excite and which inhibit'],
  ['inclusion', 'Connectome inclusion rule', 'Which bodies count as neurons'],
  ['stimulation', 'Poisson input', 'How sensory neurons are driven'],
  ['ambient', 'Resting receptor rates', 'Olfactory neurons at rest'],
  ['tonic', 'Tonic drives', 'Other neurons at rest'],
  ['gap_junctions', 'Gap junctions', 'Electrical synapses in the antennal lobe'],
  ['profiles', 'Stimulus profiles', 'Partner cue sets'],
  ['courtship', 'Cue rates and time windows', 'Partner cues and encounter timing'],
  ['readout', 'Song readout', 'Criterion for a courtship decision'],
  ['dopamine', 'Dopamine gain on mAL-to-P1 inhibition', 'Dopamine state'],
  ['ethanol', 'GABA gain', 'Ethanol-like state'],
  ['cva_fit', 'cVA calibration items', 'Male pheromone (cVA) pathway'],
  ['lesions', 'Lesion phenotype cutoff', 'Silencing neurons'],
  ['analysis', 'Signal detection settings', 'How decisions are measured'],
  ['characterisation', 'Engine characterisation', 'Simulator checks'],
  ['vision', 'Visual input (flyvis eye model)', 'From the eyes to the brain'],
  ['app', 'Display settings', 'Not model parameters'],
]

export type Kind = 'fitted' | 'sweep' | 'app' | 'paper'
export const KIND_LABEL: Record<Kind, string> = { paper: 'Published', sweep: 'Swept', fitted: 'Fitted',
  app: 'Display setting' }
/** The glossary entry each type's badge shows on hover. */
export const KIND_TERM: Record<Kind, string> = { paper: 'published', sweep: 'sweep', fitted: 'fitted', app: 'display' }

export function kindOf(r: LedgerRow): Kind {
  if (r.fitted) return 'fitted'
  if (r.group === 'app') return 'app'
  if (r.sweep !== null && r.sweep !== undefined) return 'sweep'
  return 'paper'
}

const fmt = (v: unknown) => (typeof v === 'string' ? v : JSON.stringify(v))
/** A description in sentence case; a first word with inner capitals or a tool name keeps its spelling (mAL, flyvis). */
export const sentence = (s: string | null) =>
  !s || /^[a-z]+[A-Z0-9]/.test(s) || /^flyvis\b/.test(s) ? (s ?? '') : s[0].toUpperCase() + s.slice(1)
const papers = (source: string | null) => (source ?? '').split(',').map((s) => s.trim()).filter(Boolean)

export default function Ledger({ hash }: { hash: string }) {
  const { ledger, literature } = useApp()
  const [q, setQ] = useState('')
  const [only, setOnly] = useState<ReadonlySet<Kind>>(new Set())   // the types shown; none picked shows all
  const toggle = (k: Kind) => setOnly((s) => { const n = new Set(s); if (!n.delete(k)) n.add(k); return n })
  const target = decodeURIComponent(hash.match(/^#\/ledger\/(.+)$/)?.[1] ?? '')
  useEffect(() => {
    if (!target || !ledger.length) return
    document.getElementById(`ledger-${target}`)?.scrollIntoView?.({ block: 'center' })
  }, [target, ledger.length])
  const shown = useMemo(() => {
    const s = q.trim().toLowerCase()
    return ledger.filter((r) => (!s || `${r.name} ${r.desc ?? ''} ${r.source ?? ''}`.toLowerCase().includes(s))
      && (!only.size || only.has(kindOf(r))))
  }, [ledger, q, only])
  const known = new Set(LEDGER_GROUPS.map(([g]) => g))
  const groups = [...LEDGER_GROUPS, ...[...new Set(ledger.map((r) => r.group))].filter((g) => !known.has(g))
    .map((g) => [g, g, ''] as [string, string, string])]
  const present = groups.filter(([g]) => shown.some((r) => r.group === g))
  const active = useActiveSection('.sec', [present.length])
  return (
    <div className="page ledger">
      <Rail label="Groups" active={active} items={present.map(([g, head], i) => ({ id: `lg-${g}`, k: String(i + 1), title: head }))} />
      <main><Glossed>
      <PageHead kicker="Parameters" title="Model parameters and their sources" summary={<p>Every parameter in the model comes from a published study or from a range swept in the experiments.
        This page lists each one from the model’s parameter file, <span className="mono">ledger/params.yaml</span>,
        grouped by the part of the model it controls, with its value, its type and the studies it comes from. The few
        parameters fitted to a behavioural or physiological result rather than measured are marked as fitted.</p>} />
      <div className="ledger-tools">
        <input type="search" placeholder="Search parameters and sources…" value={q} onChange={(e) => setQ(e.target.value)}
          aria-label="search the parameters" />
        <span className="small muted">{ledger.length ? `${shown.length} of ${ledger.length} parameters` : 'Loading…'}</span>
        <span className={`ledger-legend${only.size ? ' filtering' : ''}`} role="group" aria-label="show parameters of a type">
          {(Object.keys(KIND_LABEL) as Kind[]).map((k) => {
            const t = findTerm(KIND_TERM[k])
            return (
              <HoverTip key={k} className="term-tip" tip={t && <><b>{t.term}</b> {t.text}<div className="tip-hint">Click to
                {only.has(k) ? ' stop showing only these.' : ' show only these.'}</div></>}>
                <button type="button" className={`kind k-${k}${only.has(k) ? ' on' : ''}`} aria-pressed={only.has(k)}
                  onClick={() => toggle(k)}>{KIND_LABEL[k]}</button>
              </HoverTip>
            )
          })}</span>
      </div>
      {present.map(([g, head, plain], i) => {
        const rows = shown.filter((r) => r.group === g)
        return (
          <Sec key={g} id={`lg-${g}`} n={String(i + 1)} title={head} tags={plain || undefined}>
            <table className="lim-table ledger-table"><tbody>
              <tr><th>Parameter</th><th>Value</th><th>Type</th><th>Source</th></tr>
              {rows.map((r) => (
                <tr key={r.name} id={`ledger-${r.name}`} className={r.name === target ? 'hl' : ''}>
                  <td><div>{sentence(r.desc)}</div><div className="mono small ledger-key"><NoGloss>{r.name}{r.scaffold ? ` · scaffold ${r.scaffold}` : ''}</NoGloss></div></td>
                  <td className="mono small"><NoGloss>{fmt(r.value).length > 80
                    ? <details><summary>{fmt(r.value).slice(0, 48)}…</summary>{fmt(r.value)}</details> : fmt(r.value)}
                    {r.unit ? ` ${r.unit}` : ''}
                    {r.sweep != null && <div className="muted">sweep {fmt(r.sweep)}</div>}</NoGloss></td>
                  {/* 2026-12-05: no glossary marks on the Type badges (each legend button above explains its type). */}
                  <td><NoGloss><span className={`kind k-${kindOf(r)}`}>{KIND_LABEL[kindOf(r)]}</span></NoGloss></td>
                  <td className="small">{papers(r.source).map((k, i) => (
                    <span key={k}>{i ? ' ' : ''}{literature[k] ? <Cite paper={k} /> : k}</span>))}</td>
                </tr>
              ))}
            </tbody></table>
          </Sec>
        )
      })}
      </Glossed></main>
    </div>
  )
}
