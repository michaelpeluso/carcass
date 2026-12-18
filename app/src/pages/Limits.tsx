// The Limitations page: what the model assumes or lacks, what that means for its answers, and the values fitted to
// fly results rather than measured. The reader text comes from limitations.ts (kept in step with the scaffolds, open
// issues and fitted values by limitations.test.ts); the fitted values and their numbers come live from the ledger.
// Laid out like the Parameters page: groups by the part of the model, a search box, type badges that filter.
// #/limits/<record or ledger key> scrolls to and highlights its row.
import { useEffect, useMemo, useState } from 'react'
import { Cite, LedgerRef } from '../components/Cite'
import LimitsMap from '../components/LimitsMap'
import { PageHead, Rail, Sec, useActiveSection } from '../components/Page'
import { Glossed, NoGloss } from '../components/Term'
import { HoverTip } from '../components/Tip'
import { findTerm } from '../glossary'
import { FITTED, LIMIT_GROUPS, LIMITATIONS, OTHER_FITTED, type LimitKind, type Limitation } from '../limitations'
import { useApp } from '../store'
import type { LedgerRow } from '../types'
import { sentence } from './Ledger'

export type RowKind = LimitKind | 'fitted'
export const ROW_LABEL: Record<RowKind, string> = { assumption: 'Assumption', problem: 'Open problem', fitted: 'Fitted' }
/** The glossary entry each type's badge shows on hover. */
export const ROW_TERM: Record<RowKind, string> = { assumption: 'scaffold', problem: 'openproblem', fitted: 'fitted' }

const KNOWN = new Set(LIMIT_GROUPS.map(([g]) => g))

type Row = { kind: 'entry'; group: string; e: Limitation } | { kind: 'fitted'; group: string; r: LedgerRow }

const rowKind = (row: Row): RowKind => (row.kind === 'fitted' ? 'fitted' : row.e.kind)
const fmt = (v: unknown) => (typeof v === 'string' ? v : JSON.stringify(v))
const isScaffold = (id: string) => /^[BC]\d+$/.test(id)
const haystack = (row: Row) => (row.kind === 'entry'
  ? [row.e.title, row.e.sci, row.e.effect, row.e.given, row.e.missing, row.e.fix, ...row.e.sources]
  : [row.r.desc ?? '', row.r.name, FITTED[row.r.name]?.effect ?? '']).join(' ').toLowerCase()

function Sources({ keys }: { keys: string[] }) {
  const literature = useApp((s) => s.literature)
  return <>{keys.map((k, i) => <span key={k}>{i ? ' ' : ''}{literature[k] ? <Cite paper={k} /> : k}</span>)}</>
}

// Rows are built by plain functions, not components, so the page's glossary walk (Glossed) reaches their text.
function entryRow(e: Limitation, hl: boolean) {
  const [first, ...rest] = e.records
  return (
    <tr key={e.id} id={`lim-${first}`} className={hl ? 'hl' : ''}>
      <td>{rest.map((r) => <span key={r} id={`lim-${r}`} />)}
        <div>{e.title}</div>
        <div className="mono small ledger-key"><NoGloss>{e.sci}{isScaffold(first) ? ` · scaffold ${first}` : ''}</NoGloss></div>
        <details className="lim-details"><summary className="small">Details</summary>
          <dl>
            <dt>What the data give</dt><dd>{e.given}</dd>
            <dt>What is missing</dt><dd>{e.missing}</dd>
            <dt>What would fix it</dt><dd>{e.fix}</dd>
          </dl>
        </details></td>
      <td><NoGloss><span className={`kind k-${e.kind}`}>{ROW_LABEL[e.kind]}</span></NoGloss></td>
      <td>{e.effect}</td>
      <td className="small"><Sources keys={e.sources} /></td>
    </tr>
  )
}

function fittedRow(r: LedgerRow, hl: boolean) {
  const f = FITTED[r.name]
  const sources = f?.sources ?? (r.source ?? '').split(',').map((s) => s.trim()).filter(Boolean)
  return (
    <tr key={r.name} id={`lim-${r.name}`} className={hl ? 'hl' : ''}>
      <td><div>{sentence(r.desc)}</div>
        <div className="small"><LedgerRef name={r.name} /></div>
        <div className="mono small"><NoGloss>{fmt(r.value)}{r.unit ? ` ${r.unit}` : ''}</NoGloss></div></td>
      <td><NoGloss><span className="kind k-fitted">{ROW_LABEL.fitted}</span></NoGloss></td>
      <td>{f?.effect ?? sentence(r.desc)}</td>
      <td className="small"><Sources keys={sources} /></td>
    </tr>
  )
}

export default function Limits({ hash = '' }: { hash?: string }) {
  const ledger = useApp((s) => s.ledger)
  const [q, setQ] = useState('')
  const [only, setOnly] = useState<ReadonlySet<RowKind>>(new Set())   // the types shown; none picked shows all
  const toggle = (k: RowKind) => setOnly((s) => { const n = new Set(s); if (!n.delete(k)) n.add(k); return n })
  const target = decodeURIComponent(hash.match(/^#\/limit(?:s|ations)\/(.+)$/)?.[1] ?? '')
  const rows: Row[] = useMemo(() => [
    ...LIMITATIONS.map((e): Row => ({ kind: 'entry', group: e.group, e })),
    ...ledger.filter((r) => r.fitted).map((r): Row => {
      const g = FITTED[r.name]?.group
      return { kind: 'fitted', group: g && KNOWN.has(g) ? g : OTHER_FITTED, r }
    }),
  ], [ledger])
  const shown = useMemo(() => {
    const s = q.trim().toLowerCase()
    return rows.filter((row) => (!s || haystack(row).includes(s)) && (!only.size || only.has(rowKind(row))))
  }, [rows, q, only])
  const groups: [string, string, string][] = [...LIMIT_GROUPS, [OTHER_FITTED, 'Other fitted values', 'Not yet summarised']]
  const present = groups.filter(([g]) => shown.some((r) => r.group === g))
  const active = useActiveSection('.sec', [present.length])
  useEffect(() => {
    if (target) document.getElementById(`lim-${target}`)?.scrollIntoView?.({ block: 'center' })
  }, [target])
  const isTarget = (row: Row) => !!target && (row.kind === 'entry' ? row.e.records.includes(target) : row.r.name === target)
  return (
    <div className="page limits">
      <Rail label="Groups" active={active} items={present.map(([g, head], i) => ({ id: `lg-${g}`, k: String(i + 1), title: head }))} />
      <main><Glossed>
      <PageHead kicker="Limitations" title="Assumptions, known problems and fitted values" summary={<p>A connectome gives the
        wiring of a brain but not everything a working brain needs. Where the data stop, the model makes an assumption,
        called a scaffold, taken from a published study and written down with what would replace it. This page lists
        those assumptions, the known problems that are still open and the few values fitted to fly results rather than
        measured, grouped by the part of the model they concern. Each one says what it means for the model’s answers.</p>} />
      <LimitsMap shown={new Set(present.map(([g]) => g))} />
      <div className="ledger-tools">
        <input type="search" placeholder="Search limitations and sources…" value={q} onChange={(e) => setQ(e.target.value)}
          aria-label="search the limitations" />
        <span className="small muted">{`${shown.length} of ${rows.length} limitations`}</span>
        <span className={`ledger-legend${only.size ? ' filtering' : ''}`} role="group" aria-label="show limitations of a type">
          {(Object.keys(ROW_LABEL) as RowKind[]).map((k) => {
            const t = findTerm(ROW_TERM[k])
            return (
              <HoverTip key={k} className="term-tip" tip={t && <><b>{t.term}</b> {t.text}<div className="tip-hint">Click to
                {only.has(k) ? ' stop showing only these.' : ' show only these.'}</div></>}>
                <button type="button" className={`kind k-${k}${only.has(k) ? ' on' : ''}`} aria-pressed={only.has(k)}
                  onClick={() => toggle(k)}>{ROW_LABEL[k]}</button>
              </HoverTip>
            )
          })}</span>
      </div>
      {present.map(([g, head, plain], i) => (
        <Sec key={g} id={`lg-${g}`} n={String(i + 1)} title={head} tags={plain}>
          <table className="lim-table ledger-table lim-reader"><tbody>
            <tr><th>Limitation</th><th>Type</th><th>What it means for the results</th><th>Sources</th></tr>
            {shown.filter((row) => row.group === g).map((row) => (row.kind === 'entry'
              ? entryRow(row.e, isTarget(row)) : fittedRow(row.r, isTarget(row))))}
          </tbody></table>
        </Sec>
      ))}
      </Glossed></main>
    </div>
  )
}
