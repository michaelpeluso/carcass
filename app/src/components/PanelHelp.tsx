// The one "?" in a panel's header (2026-11-27: one per panel, never one per item). Its popover explains every
// technical item of the panel in one plain line and links each to its entry on the Sources page, which links on to
// the DOI or the raw data.
import { useCallback, useEffect, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { HELP, sourceHref, type HelpItem, type PanelId, type SourceRef } from '../sources'
import { useApp } from '../store'
import { Cite, CiteText, LedgerRef } from './Cite'

export function refLabel(ref: SourceRef, literature: Record<string, { short: string }>): string {
  if ('paper' in ref) return literature[ref.paper]?.short ?? ref.paper
  if ('ledger' in ref) return ref.ledger
  if ('result' in ref) return `results: ${ref.result}`
  if ('run' in ref) return "this run's manifest"
  return 'made up for the app'
}

export function SourceLinks({ refs }: { refs: SourceRef[] }) {
  const literature = useApp((s) => s.literature)
  const manifest = useApp((s) => s.result?.manifest ?? null)
  return (
    <span className="src-links">
      {refs.map((r, i) => ('paper' in r ? <Cite key={i} paper={r.paper} />
        : 'ledger' in r ? <LedgerRef key={i} name={r.ledger} />
          : <a key={i} href={sourceHref(r, manifest)}>{refLabel(r, literature)}</a>))}
    </span>
  )
}

/** The popover's place: in the page body, fixed under its "?" and kept inside the window, so no panel that clips its
 * contents (the round-10 plates) can cut it off. Above the "?" when there is more room there. */
function placeBelow(anchor: HTMLElement | null): CSSProperties {
  const W = 330
  const r = anchor?.getBoundingClientRect()
  const vw = typeof window === 'undefined' ? 1280 : window.innerWidth
  const vh = typeof window === 'undefined' ? 800 : window.innerHeight
  if (!r) return { position: 'fixed', left: 8, top: 8, width: Math.min(W, vw - 16) }
  const left = Math.max(8, Math.min(r.right - W, vw - W - 8))
  const below = vh - r.bottom - 14
  const above = r.top - 14
  const style: CSSProperties = { position: 'fixed', left, width: Math.min(W, vw - 16), right: 'auto' }
  if (below >= 260 || below >= above) return { ...style, top: r.bottom + 6, maxHeight: Math.min(420, below) }
  return { ...style, bottom: vh - r.top + 6, top: 'auto', maxHeight: Math.min(420, above) }
}

/** Closes an open popover on a click outside its anchor and itself, or on Escape. */
function useDismiss(open: boolean, close: () => void, box: React.RefObject<HTMLElement | null>,
  pop: React.RefObject<HTMLElement | null>) {
  useEffect(() => {
    if (!open) return
    const away = (e: MouseEvent) => {
      const t = e.target as Node
      if (!box.current?.contains(t) && !pop.current?.contains(t)) close()
    }
    const esc = (e: KeyboardEvent) => { if (e.key === 'Escape') close() }
    document.addEventListener('mousedown', away)
    document.addEventListener('keydown', esc)
    return () => { document.removeEventListener('mousedown', away); document.removeEventListener('keydown', esc) }
  }, [open, close, box, pop])
}

/** A button that opens a popover in the page body, placed like the "?" popovers (round 14: details open over the
 *  page instead of folding open in place, so the card that holds the button never changes size). */
export function PopButton({ label, title, children }: { label: string; title: string; children: ReactNode }) {
  const [open, setOpen] = useState(false)
  const box = useRef<HTMLSpanElement>(null)
  const pop = useRef<HTMLDivElement>(null)
  const close = useCallback(() => setOpen(false), [])
  useDismiss(open, close, box, pop)
  return (
    <span className="pop-anchor" ref={box}>
      <button type="button" className="pop-btn" aria-expanded={open} onClick={() => setOpen(!open)}>
        {label} <span aria-hidden>{open ? '▴' : '▸'}</span></button>
      {open && createPortal(
        <div className="help-pop details-pop" role="dialog" aria-label={title} ref={pop} style={placeBelow(box.current)}>
          <button type="button" className="x" aria-label="close" onClick={close}>×</button>
          <b className="help-title">{title}</b>
          {children}
        </div>, document.body)}
    </span>
  )
}

/** extra: refs added to an item by label at render time (e.g. the saved rate's actual result file). */
export default function PanelHelp({ panel, extra }: { panel: PanelId; extra?: Record<string, SourceRef[]> }) {
  const [open, setOpen] = useState(false)
  const box = useRef<HTMLSpanElement>(null)
  const pop = useRef<HTMLSpanElement>(null)
  const help = HELP[panel]
  const close = useCallback(() => setOpen(false), [])
  useDismiss(open, close, box, pop)
  const items: HelpItem[] = help.items.map((it) => (extra?.[it.label] ? { ...it, refs: [...extra[it.label], ...it.refs] } : it))
  return (
    <span className="help" ref={box}>
      <button type="button" className="q" aria-label={`Explain: ${help.title}`} aria-expanded={open}
        onClick={() => setOpen(!open)}>?</button>
      {open && createPortal(
        <span className="help-pop" role="dialog" aria-label={help.title} ref={pop} style={placeBelow(box.current)}>
          <b className="help-title">{help.title}</b>
          <span className="help-intro"><CiteText text={help.intro} /></span>
          {items.map((it) => (
            <span key={it.label} className="help-item">
              <b>{it.label}</b> <CiteText text={it.plain} /> <SourceLinks refs={it.refs} />
            </span>
          ))}
          <a className="help-all" href="#/references">All references</a>
        </span>, document.body)}
    </span>
  )
}
