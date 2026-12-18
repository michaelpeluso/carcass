// IEEE-style references across the app (2026-11-30): a paper is cited as [n], its number being its place on
// the Sources page, and hovering it shows the paper as the app used to name it ("Toda et al. 2012") with its title,
// in the flow chart's tip. A ledger key stays as written and its hover shows the ledger row without its source
// ("F-cell rate during a tap · 60 Hz"). CiteText turns the "(Author et al. Year)" citations inside the app's
// stored sentences into [n] when it renders them, so the strings in sources.ts and glossary.ts stay readable.
import { Fragment, useMemo, type ReactNode } from 'react'
import { useApp } from '../store'
import type { LedgerRow, Literature } from '../types'
import { HoverTip } from './Tip'

/** Each paper's IEEE number: its 1-based place in the catalogue order, which is the Sources page's order. */
export function citeNumbers(literature: Record<string, Literature>): Record<string, number> {
  return Object.fromEntries(Object.keys(literature).map((k, i) => [k, i + 1]))
}

export function useCiteNumbers(): Record<string, number> {
  const literature = useApp((s) => s.literature)
  return useMemo(() => citeNumbers(literature), [literature])
}

const fmt = (v: unknown) => (typeof v === 'string' ? v : JSON.stringify(v))

/** A ledger row in one line, without its source: "desc · value unit" (a swept number shows its sweep). */
export function ledgerLine(row: LedgerRow | undefined): string {
  if (!row) return ''
  const raw = row.value ?? row.sweep
  let value = raw === null || raw === undefined ? '' : fmt(raw)
  if (value.length > 60) value = `${value.slice(0, 57)}…`
  const shown = value ? `${row.value == null && row.sweep != null ? 'sweep ' : ''}${value}${row.unit ? ` ${row.unit}` : ''}` : ''
  return [row.desc ?? row.name, shown].filter(Boolean).join(' · ')
}

/** An inline link with the app's hover box (Tip.tsx): a bold title over a line of text. */
function WithTip({ title, text, className, href, children }: { title: string; text: string; className: string; href: string;
  children: ReactNode }) {
  const tip = title || text ? <>{title && <b>{title}</b>}{text && <div>{text}</div>}</> : null
  return <HoverTip tip={tip} className="cite-tip"><a className={className} href={href}>{children}</a></HoverTip>
}

/** [n] for a paper, or [n, extra] for a place in it ("Fig. 3D"); links to its Sources entry. */
export function Cite({ paper, extra }: { paper: string; extra?: string }) {
  const literature = useApp((s) => s.literature)
  const n = useCiteNumbers()[paper]
  const p = literature[paper]
  return (
    <WithTip className="cite" href={`#/sources/paper/${paper}`} title={p?.short ?? paper} text={p?.ieee?.title ?? ''}>
      [{n ?? '?'}{extra ? `, ${extra}` : ''}]
    </WithTip>
  )
}

/** A ledger key as written, linking to its Ledger row; the hover shows the row without its source. */
export function LedgerRef({ name }: { name: string }) {
  const ledger = useApp((s) => s.ledger)
  const row = ledger.find((r) => r.name === name)
  return <WithTip className="mono ledger-ref" href={`#/ledger/${name}`} title="" text={ledgerLine(row) || name}>{name}</WithTip>
}

const escape = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

/** Splits a sentence into text and citations: "(Short)" and "(Short, extra)" become [n] and [n, extra]; a bare
 *  "Short" used as a subject becomes "Author et al. [n]"; a catalogue key, as the scored items name their sources
 *  ("zhang2018 Table S1 rows 46-47"), becomes [n] or [n, Table S1 rows 46-47]. Exported for tests. */
export function splitCites(text: string, literature: Record<string, Literature>):
  (string | { paper: string; extra?: string; lead?: string })[] {
  const byShort = new Map(Object.entries(literature).map(([k, p]) => [p.short, k]))
  if (!byShort.size || !text) return [text]
  const alts = [...byShort.keys()].sort((a, b) => b.length - a.length).map(escape).join('|')
  const keys = Object.keys(literature).sort((a, b) => b.length - a.length).map(escape).join('|')
  const place = String.raw`(?: ((?:Extended Data Fig\.|Figs?\.|Table) [\w-]+(?:\.[\w-]+)*(?:,? (?:rows? )?\d[\w-]*)*))?`
  const re = new RegExp(String.raw`\((${alts})(, [^()]*)?\)|(${alts})|\b(${keys})\b` + place, 'g')
  const out: (string | { paper: string; extra?: string; lead?: string })[] = []
  let last = 0
  for (const m of text.matchAll(re)) {
    const at = m.index ?? 0
    if (at > last) out.push(text.slice(last, at))
    if (m[1]) out.push({ paper: byShort.get(m[1])!, extra: m[2] ? m[2].slice(2) : undefined })
    else if (m[3]) out.push({ paper: byShort.get(m[3])!, lead: m[3].replace(/\s+\d{4}[a-z]?$/, '') })
    else out.push({ paper: m[4], extra: m[5] })
    last = at + m[0].length
  }
  if (last < text.length) out.push(text.slice(last))
  return out
}

/** A stored sentence with its citations shown as IEEE numbers. */
export function CiteText({ text }: { text: string }) {
  const literature = useApp((s) => s.literature)
  const parts = useMemo(() => splitCites(text, literature), [text, literature])
  return <>{parts.map((p, i) => (typeof p === 'string' ? <Fragment key={i}>{p}</Fragment>
    : <Fragment key={i}>{p.lead ? `${p.lead} ` : ''}<Cite paper={p.paper} extra={p.extra} /></Fragment>))}</>
}
