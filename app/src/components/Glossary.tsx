// The glossary panel, opened from the nav (terms in ../glossary.ts, shared with the Home page). A search box filters
// term names and text (2026-11-29); terms show in groups; a term with a source links its Sources entry.
// Clicking a marked word on a page opens it at that term (DEC-055): the search clears and the entry is highlighted.
import { useEffect, useState } from 'react'
import { useApp } from '../store'
import { filterTerms, GROUPS } from '../glossary'
import { sourceHref } from '../sources'
import { Cite, CiteText, LedgerRef } from './Cite'

export default function Glossary() {
  const [q, setQ] = useState('')
  const { focus, n } = useApp((s) => s.glossary)
  const onClose = useApp((s) => s.closeGlossary)
  useEffect(() => { if (focus) setQ('') }, [focus, n])
  useEffect(() => {   // once the search is clear, the asked-for entry is in the list
    if (focus && !q) document.getElementById(`gl-${focus}`)?.scrollIntoView({ block: 'center' })
  }, [focus, n, q])
  const terms = filterTerms(q)
  return (
    <div className="glossary" aria-label="glossary">
      <div className="glossary-top">
      <div className="glossary-head"><b>Glossary</b>
        <button type="button" className="x" aria-label="close glossary" onClick={onClose}>✕</button></div>
      <input className="glossary-search" type="search" placeholder="Search terms…" aria-label="search glossary"
        value={q} onChange={(e) => setQ(e.target.value)} autoFocus />
      </div>
      {terms.length === 0 && <p className="small muted">No term matches “{q}”.</p>}
      {GROUPS.map((g) => {
        const inGroup = terms.filter((t) => t.group === g)
        return inGroup.length ? (
          <dl key={g}>
            <h6>{g}</h6>
            {inGroup.map((t) => (
              <div key={t.id} id={`gl-${t.id}`} className={t.id === focus ? 'hit' : undefined}>
                <dt>{t.term}</dt>
                <dd><CiteText text={t.text} />{t.ref && <> {'paper' in t.ref ? <Cite paper={t.ref.paper} />
                  : 'ledger' in t.ref ? <LedgerRef name={t.ref.ledger} /> : <a href={sourceHref(t.ref)}>source</a>}</>}</dd>
              </div>
            ))}
          </dl>
        ) : null
      })}
    </div>
  )
}
