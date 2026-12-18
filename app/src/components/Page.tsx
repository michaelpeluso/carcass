// The parts every long page shares (shared look, DEC-054): a contents rail at the left
// that follows the reader, a page head (kicker, title, author line, summary set like an abstract) and numbered
// sections. Taken from the Mind page's layout so all six long pages read the same way.
import { useEffect, useState, type ReactNode } from 'react'
import PanelHelp from './PanelHelp'
import type { MindPanelId } from '../sources'

export const BYLINE = 'Michael Peluso · CS 6795 Cognitive Science · Georgia Institute of Technology · Fall 2026'

export interface RailItem { id: string; k: string; title: ReactNode; extra?: ReactNode }

/** The id of the section the reader is in, from an IntersectionObserver over `selector`; '' where unsupported. */
export function useActiveSection(selector: string, deps: unknown[] = []): string {
  const [active, setActive] = useState('')
  useEffect(() => {
    if (typeof IntersectionObserver === 'undefined') return
    const obs = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) setActive(e.target.id) }),
      { rootMargin: '-20% 0px -70% 0px' })
    document.querySelectorAll(selector).forEach((s) => obs.observe(s))
    return () => obs.disconnect()
  }, [selector, ...deps])   // eslint-disable-line react-hooks/exhaustive-deps
  return active
}

const goTo = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' })

export function Rail({ label, items, active, children }: { label: string; items: RailItem[]; active: string;
  children?: ReactNode }) {
  return (
    <nav className="rail" aria-label={label}>
      <h6>{label}</h6>
      {items.map((it) => (
        <a key={it.id} href={window.location.hash || '#/'} className={active === it.id ? 'on' : ''}
          onClick={(e) => { e.preventDefault(); goTo(it.id) }}>
          <span className="k">{it.k}</span><span>{it.title}</span>{it.extra ?? <span />}</a>
      ))}
      {children}
    </nav>
  )
}

export function PageHead({ kicker, title, byline, summary }: { kicker: string; title: ReactNode; byline?: boolean;
  summary: ReactNode }) {
  return (
    <div className="page-head">
      <div className="kicker">{kicker}</div>
      <h1 className="page-title">{title}</h1>
      {byline && <div className="byline">{BYLINE}</div>}
      <div className="abstract"><span className="lbl">Summary</span><div className="lede">{summary}</div></div>
    </div>
  )
}

export function Sec({ id, n, title, tags, panel, children }: { id: string; n: string; title: ReactNode; tags?: string;
  panel?: MindPanelId; children: ReactNode }) {
  return (
    <section id={id} data-panel={panel} className="sec">
      <div className="sh"><span className="n">{n}</span><h2>{title}</h2>{tags && <span className="tags">{tags}</span>}
        {panel && <PanelHelp panel={panel} />}</div>
      {children}
    </section>
  )
}
