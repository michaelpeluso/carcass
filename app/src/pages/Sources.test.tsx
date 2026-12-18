import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import Sources, { parseSourcesHash } from './Sources'
import { useApp } from '../store'
import type { LedgerRow, SavedRow } from '../types'

beforeEach(() => {
  useApp.setState({
    literature: {
      kallman2015: { short: 'Kallman et al. 2015', citation: 'Kallman BR, Kim H, Scott K (2015). ...',
        doi: '10.7554/eLife.11188', url: 'https://doi.org/10.7554/eLife.11188', used_for: 'F and M cell routes' },
      toda2012: { short: 'Toda et al. 2012', citation: 'Toda H ... (2012).', doi: '10.1/x', url: 'https://doi.org/10.1/x',
        used_for: null },
    },
    ledger: [{ name: 'courtship.f_cell_rate_hz', group: 'courtship', value: 60, sweep: [38, 81], unit: 'Hz',
      desc: 'F-cell rate during a tap', scaffold: 'C2', source: 'toda2012', note: 'mean +/- 1 SEM', fitted: false } as LedgerRow],
    saved: [{ file: 'calibration_m2_cva_da_fa' }, { file: 'calibration_m2_cva_da_fa' }] as SavedRow[],
  })
})
afterEach(() => { cleanup(); useApp.getState().reset() })

test('paper entry links its DOI', () => {
  render(<Sources hash="#/sources" />)
  expect(screen.getByText('doi: 10.7554/eLife.11188').getAttribute('href')).toBe('https://doi.org/10.7554/eLife.11188')
})

test('the model numbers moved to the Ledger page; Sources links there', () => {
  render(<Sources hash="#/sources" />)
  expect(screen.getByText('the Parameters page', { selector: 'a' }).getAttribute('href')).toBe('#/parameters')
})

test('result entry links its raw rows', () => {
  render(<Sources hash="#/sources" />)
  expect(screen.getByText('2 saved cells')).toBeTruthy()
  const raw = screen.getAllByText('raw data').map((a) => a.getAttribute('href'))
  expect(raw).toContain('/api/saved?file=calibration_m2_cva_da_fa')
})

test('#/sources/paper/kallman2015 highlights that entry', () => {
  const { container } = render(<Sources hash="#/sources/paper/kallman2015" />)
  const hl = container.querySelectorAll('.src-entry.hl')
  expect(hl).toHaveLength(1)
  expect(hl[0].id).toBe('src-paper-kallman2015')
})

test('hash parsing', () => {
  expect(parseSourcesHash('#/sources/ledger/dopamine.fitted_gain')).toEqual({ kind: 'ledger', key: 'dopamine.fitted_gain' })
  expect(parseSourcesHash('#/sources')).toBeNull()
  expect(parseSourcesHash('#/sources/fiction')).toEqual({ kind: 'fiction', key: '' })
})

test('#/sources/result/decision_f1_da shows the Mind page summary file, highlighted, with its raw link', async () => {
  vi.stubGlobal('fetch', vi.fn(async (url: string) => ({
    ok: true, json: async () => (url === '/api/summary'
      ? { decision_f1_da: 'results/c2/decision_f1/decision_f1_da.json' } : null),
  })))
  try {
    const { container } = render(<Sources hash="#/sources/result/decision_f1_da" />)
    expect(await screen.findByText('results/c2/decision_f1/decision_f1_da.json')).toBeTruthy()
    const hl = container.querySelectorAll('.src-entry.hl')
    expect(hl).toHaveLength(1)
    expect(hl[0].id).toBe('src-result-decision_f1_da')
    expect(hl[0].querySelector('a')?.getAttribute('href')).toBe('/api/summary/decision_f1_da')
  } finally { vi.unstubAllGlobals() }
})
