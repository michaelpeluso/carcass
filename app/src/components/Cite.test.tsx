import { afterEach, beforeEach, expect, test } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { Cite, CiteText, LedgerRef, citeNumbers, ledgerLine, splitCites } from './Cite'
import { useApp } from '../store'
import type { LedgerRow, Literature } from '../types'

const LIT: Record<string, Literature> = {
  toda2012: { short: 'Toda et al. 2012', citation: '', doi: null, url: null, used_for: null,
    ieee: { authors: 'H. Toda, X. Zhao, and B. J. Dickson', title: 'The female aphrodisiac', venue: 'Cell Reports', details: ', 2012.' } },
  zhang2018: { short: 'Zhang et al. 2018', citation: '', doi: null, url: null, used_for: null },
}
const ROW = { name: 'courtship.f_cell_rate_hz', group: 'courtship', value: 60, sweep: null, unit: 'Hz',
  desc: 'F-cell rate during a tap', scaffold: null, source: 'toda2012', note: null, fitted: false } as LedgerRow

beforeEach(() => useApp.setState({ literature: LIT, ledger: [ROW] }))
afterEach(() => { cleanup(); useApp.getState().reset() })

test('papers are numbered in Sources-page order', () => {
  expect(citeNumbers(LIT)).toEqual({ toda2012: 1, zhang2018: 2 })
})

test('stored citations become IEEE numbers: in brackets, with a place, or as a subject', () => {
  expect(splitCites('F cells fire (Toda et al. 2012).', LIT)).toEqual(['F cells fire ', { paper: 'toda2012' }, '.'])
  expect(splitCites('Rates (Zhang et al. 2018, Table S1).', LIT))
    .toEqual(['Rates ', { paper: 'zhang2018', extra: 'Table S1' }, '.'])
  expect(splitCites('Zhang et al. 2018 show it.', LIT)).toEqual([{ paper: 'zhang2018', lead: 'Zhang et al.' }, ' show it.'])
  expect(splitCites('No citation here.', LIT)).toEqual(['No citation here.'])
  expect(splitCites('zhang2018 Table S1 rows 46-47 (wild type); toda2012 Fig. 3.', LIT)).toEqual([
    { paper: 'zhang2018', extra: 'Table S1 rows 46-47' }, ' (wild type); ', { paper: 'toda2012', extra: 'Fig. 3' }, '.'])
})

test('a citation shows [n], links its Sources entry and names the paper on hover', () => {
  render(<p><CiteText text="F cells fire (Toda et al. 2012)." /> <Cite paper="zhang2018" extra="Fig. 5" /></p>)
  const a = screen.getByText('[1]')
  expect(a.getAttribute('href')).toBe('#/sources/paper/toda2012')
  expect(screen.getByText('[2, Fig. 5]')).toBeTruthy()
  fireEvent.mouseMove(a, { clientX: 10, clientY: 10 })
  const tip = screen.getByRole('tooltip')
  expect(tip.textContent).toContain('Toda et al. 2012')
  expect(tip.textContent).toContain('The female aphrodisiac')
})

test('a ledger key stays as written and shows its row without the source on hover', () => {
  expect(ledgerLine(ROW)).toBe('F-cell rate during a tap · 60 Hz')
  render(<LedgerRef name="courtship.f_cell_rate_hz" />)
  const a = screen.getByText('courtship.f_cell_rate_hz')
  expect(a.getAttribute('href')).toBe('#/ledger/courtship.f_cell_rate_hz')
  fireEvent.mouseMove(a, { clientX: 10, clientY: 10 })
  expect(screen.getByRole('tooltip').textContent).toBe('F-cell rate during a tap · 60 Hz')
})

// Group C (2026-12-05): the course readings' short names, as the server derives them, resolve in stored text.
test('course readings in stored strings resolve to citations', () => {
  const lit = Object.fromEntries(Object.entries({ marr1982: 'Marr 1982', simon1996: 'Simon 1996', rogers2014:
    'Rogers and McClelland 2014', langley2009: 'Langley et al. 2009', brooks1991: 'Brooks 1991', markman1999:
    'Markman 1999', thagard2005: 'Thagard 2005', bechtel1998: 'Bechtel et al. 1998' }).map(([k, short]) =>
    [k, { short, citation: '', doi: null, url: null, used_for: null }])) as Record<string, Literature>
  expect(splitCites('Knowledge (Rogers and McClelland 2014, section 3.2.4).', lit))
    .toEqual(['Knowledge ', { paper: 'rogers2014', extra: 'section 3.2.4' }, '.'])
  expect(splitCites('A hub (Langley et al. 2009).', lit)).toEqual(['A hub ', { paper: 'langley2009' }, '.'])
  expect(splitCites('Levels (Marr 1982).', lit)).toEqual(['Levels ', { paper: 'marr1982' }, '.'])
  expect(splitCites('Simon 1996, satisficing', lit)).toEqual([{ paper: 'simon1996', lead: 'Simon' }, ', satisficing'])
  expect(splitCites('Rogers and McClelland 2014, section 2.2', lit))
    .toEqual([{ paper: 'rogers2014', lead: 'Rogers and McClelland' }, ', section 2.2'])
})
