// Glossary words in the page text (DEC-055; docs/TODO.md items 11 and 13). `Glossed` wraps a page's text and marks
// each glossary word at its first use on that page, found by glossary.ts's matcher; hovering a mark shows the term
// and its definition in the app's hover box, and clicking it opens the Glossary at that term. `T` marks a word by
// hand (symbols such as c, which the matcher never finds); `NoGloss` keeps a phrase unmarked.
import { Children, cloneElement, isValidElement, type KeyboardEvent, type ReactElement, type ReactNode } from 'react'
import { findTerm, matchTerms } from '../glossary'
import { useApp } from '../store'
import { HoverTip } from './Tip'

/** A glossary word: dotted underline, its definition on hover or focus, the Glossary on click or Enter. */
export function T({ id, children }: { id: string; children: ReactNode }) {
  const open = useApp((s) => s.openGlossary)
  const t = findTerm(id)
  if (!t) return <>{children}</>
  const onKey = (e: KeyboardEvent) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(id) } }
  return (
    <HoverTip tip={<><b>{t.term}</b> {t.text}</>} className="term-tip">
      <span className="term" role="button" tabIndex={0} data-term={id} onClick={() => open(id)} onKeyDown={onKey}>{children}</span>
    </HoverTip>
  )
}

/** Text the page walk leaves unmarked (an everyday use of a glossary word, a reference list). */
export function NoGloss({ children }: { children: ReactNode }) {
  return <>{children}</>
}

// Elements whose text is never marked: headings, links, buttons, code, drawings and form fields.
const SKIP = new Set(['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'a', 'button', 'code', 'svg', 'select', 'textarea', 'title'])

function markText(text: string, seen: Set<string>): ReactNode {
  const out: ReactNode[] = []
  let at = 0
  for (const m of matchTerms(text)) {
    if (seen.has(m.id)) continue
    seen.add(m.id)
    if (m.start > at) out.push(text.slice(at, m.start))
    out.push(<T key={`g${m.start}`} id={m.id}>{text.slice(m.start, m.end)}</T>)
    at = m.end
  }
  if (!out.length) return text
  if (at < text.length) out.push(text.slice(at))
  return out
}

type Walkable = { children?: ReactNode; summary?: ReactNode; id?: string }

function walk(node: ReactNode, seen: Set<string>): ReactNode {
  if (typeof node === 'string') return markText(node, seen)
  if (!isValidElement(node)) return node
  const el = node as ReactElement<Walkable>
  if (typeof el.type === 'string' && SKIP.has(el.type)) return el
  if (el.type === NoGloss) return el
  if (el.type === T) { if (el.props.id) seen.add(el.props.id); return el }
  const next: Walkable = {}
  if (el.props.summary !== undefined) next.summary = gloss(el.props.summary, seen)   // a page head's abstract
  if (el.props.children !== undefined && typeof el.props.children !== 'function') next.children = gloss(el.props.children, seen)
  return Object.keys(next).length ? cloneElement(el, next) : el
}

/** Marks the first use of each glossary word not yet in `seen`, in document order. Exported for tests. */
export function gloss(node: ReactNode, seen: Set<string>): ReactNode {
  return Array.isArray(node) ? Children.map(node, (c) => walk(c, seen)) : walk(node, seen)
}

/** A page's text with its glossary words marked, each once. */
export function Glossed({ children }: { children: ReactNode }) {
  return <>{gloss(children, new Set())}</>
}
