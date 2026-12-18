import { afterEach, expect, test, vi } from 'vitest'
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { aliasesOf, filterTerms, findTerm, GROUPS, matchTerms, TERMS } from './glossary'
import Glossary from './components/Glossary'
import { useApp } from './store'
import App from './App'

afterEach(() => { cleanup(); useApp.getState().reset(); vi.unstubAllGlobals() })

test('terms: unique ids, at least 40, every group used, every term has text', () => {
  expect(new Set(TERMS.map((t) => t.id)).size).toBe(TERMS.length)
  expect(TERMS.length).toBeGreaterThanOrEqual(40)
  for (const g of GROUPS) expect(TERMS.some((t) => t.group === g), g).toBe(true)
  for (const t of TERMS) expect(t.text.length).toBeGreaterThan(10)
  expect(findTerm('p1')?.term).toMatch(/P1/)
})

test('search matches name or text, ignores case, empty query gives all', () => {
  expect(filterTerms('DOPA').map((t) => t.id)).toContain('dopamine')
  expect(filterTerms('wing').map((t) => t.id)).toContain('song')
  expect(filterTerms('zzzz')).toEqual([])
  expect(filterTerms('  ')).toHaveLength(TERMS.length)
})

test('the panel filters as you type and says when nothing matches', () => {
  render(<Glossary />)
  expect(document.querySelectorAll('dt')).toHaveLength(TERMS.length)
  const box = screen.getByLabelText('search glossary')
  fireEvent.change(box, { target: { value: 'octopamine' } })
  expect([...document.querySelectorAll('dt')].map((d) => d.textContent)).toContain('Octopamine')
  expect(document.querySelectorAll('dt').length).toBeLessThan(TERMS.length)
  fireEvent.change(box, { target: { value: 'qqqq' } })
  expect(screen.getByText(/No term matches/)).toBeTruthy()
})

test('aliases come from the name, its parentheses, or match', () => {
  expect(aliasesOf(findTerm('p1')!)).toEqual(expect.arrayContaining(['Decision centre', 'P1']))
  expect(aliasesOf(findTerm('fruitless')!)).toEqual(expect.arrayContaining(['fruitless', 'doublesex']))
  expect(aliasesOf(findTerm('criterion')!)).not.toContain('c')        // one-letter symbols are marked by hand
  expect(aliasesOf(findTerm('fitted')!)).not.toContain('measured')    // match replaces generic name parts
})

test('matchTerms: whole words, plural, case rules, longest wins', () => {
  const ids = (s: string) => matchTerms(s).map((m) => m.id)
  expect(ids('Neurons excite or inhibit')).toEqual(['neuron', 'excite', 'excite'])
  expect(ids('a modelled tap')).toEqual(['tap'])                       // no "model" inside "modelled"
  expect(ids('Taps and taps')).toEqual(['tap', 'tap'])                 // plain words ignore case
  expect(ids('p1 and gaba')).toEqual([])                              // acronyms and names keep case
  expect(ids('P1 and pC1 and ORN_DA1')).toEqual(['p1', 'pc1'])        // underscore joins a word
  expect(ids('the MaleCNS connectome')).toEqual(['malecns', 'connectome'])
  expect(ids('Male-scent smell (Or67d)')[0]).toBe('or67d')            // longest alias at a position
  expect(ids('RES-P1-LESION and courtship.tap_window_ms')).toEqual([])   // codes and ledger keys are names
  expect(ids('then the tap. A tap')).toEqual(['tap', 'tap'])          // a full stop is not part of a name
  expect(ids('50 Hz sensitivity, then sensitivity')).toEqual(['dprime'])   // `not` phrases are everyday uses
  const m = matchTerms('one tap')[0]
  expect([m.start, m.end]).toEqual([4, 7])
})

test('the ten new terms and the VNC alias exist', () => {
  for (const id of ['malecns', 'flywire', 'pc1', 'orn', 'glomerulus', 'pn', 'threshold', 'refractory',
    'mushroombody', 'alcohol']) expect(findTerm(id), id).toBeTruthy()
  expect(matchTerms('the VNC')[0].id).toBe('nervecord')
})

test('openGlossary(id) clears the search, highlights the entry and scrolls to it, again on a second call', () => {
  const scroll = vi.fn()
  Element.prototype.scrollIntoView = scroll
  render(<Glossary />)
  fireEvent.change(screen.getByLabelText('search glossary'), { target: { value: 'octopamine' } })
  act(() => useApp.getState().openGlossary('p1'))
  expect((screen.getByLabelText('search glossary') as HTMLInputElement).value).toBe('')
  expect(document.getElementById('gl-p1')!.className).toContain('hit')
  expect(document.querySelectorAll('.glossary .hit')).toHaveLength(1)
  const calls = scroll.mock.calls.length
  expect(calls).toBeGreaterThan(0)
  act(() => useApp.getState().openGlossary('p1'))
  expect(scroll.mock.calls.length).toBeGreaterThan(calls)
})

test('the close button closes the panel through the store', () => {
  act(() => useApp.getState().openGlossary())
  render(<Glossary />)
  fireEvent.click(screen.getByLabelText('close glossary'))
  expect(useApp.getState().glossary.open).toBe(false)
})

test('the nav button toggles the panel', () => {
  vi.stubGlobal('fetch', async () => ({ ok: false, json: async () => ({}), text: async () => '' }))
  render(<App />)
  expect(document.querySelector('.glossary')).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'Glossary' }))
  expect(document.querySelector('.glossary')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Glossary' }))
  expect(document.querySelector('.glossary')).toBeNull()
})

test('opening from the nav starts at the top, not at the last clicked term', () => {
  act(() => useApp.getState().openGlossary('p1'))
  act(() => useApp.getState().closeGlossary())
  act(() => useApp.getState().toggleGlossary())
  expect(useApp.getState().glossary).toMatchObject({ open: true, focus: null })
})

// Group C item 9 (2026-12-05): the two computing ideas Home now explains are glossary terms.
test('neural network and machine learning are glossary terms that mark page text', () => {
  expect(findTerm('neuralnet')?.group).toBe('Computing')
  expect(findTerm('ml')?.group).toBe('Computing')
  expect(matchTerms('a neural network trained by machine learning').map((m) => m.id)).toEqual(['neuralnet', 'ml'])
})
