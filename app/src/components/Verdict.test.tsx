import { afterEach, expect, test } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import Verdict from './Verdict'
import { useApp } from '../store'
import type { Knobs, SavedRow } from '../types'

afterEach(() => { cleanup(); useApp.getState().reset() })

const knobs = {
  state: [{ id: 'dopamine_gain', fitted: 0.138 }],
  cues: [{ id: 'f_cells_fore', levels: [38, 81] }],
  quickrate_taps: 32,
} as unknown as Knobs

test('shows the saved rate for this fly; n, interval and file are under Setup & details', () => {
  const row = { file: 'calibration_m2_cva_da_fa', state: 'dopamine', condition: 'baseline', profile: 'virgin_female',
    point: 1, scene: null, yes: 0.462, n: 195, ci_low: 0.393, ci_high: 0.532 } as unknown as SavedRow
  useApp.setState({ knobs, saved: [row], state: { dopamine_gain: 0.138 }, cues: { f_cells_fore: 81 } })
  render(<Verdict result={null} frame={0} />)
  expect(screen.getByText('46%')).toBeTruthy()
  expect(screen.getByText('(39%–53%)')).toBeTruthy()
  expect(screen.getByText(/Chance he courts Vera/)).toBeTruthy()
  expect(screen.queryByText(/195 saved meetings/)).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: /Setup & details/ }))
  expect(screen.getByText(/195 saved meetings, 95% interval · calibration_m2_cva_da_fa/)).toBeTruthy()
})

test('a brain state with no saved row says so and never shows a single tap as a rate', () => {
  useApp.setState({ knobs, saved: [], state: { dopamine_gain: 0.138, gaba_gain: 1.25, scene: 'loom' }, cues: { f_cells_fore: 81 } })
  render(<Verdict result={null} frame={0} />)
  expect(screen.getByText(/No saved rate for this brain state/)).toBeTruthy()
  expect(screen.queryByText(/\d+%/)).toBeNull()
})

test('the moving-dot line is reserved always and shown only for a dot scene, with its own "?" (round 14)', () => {
  useApp.setState({ knobs, saved: [], state: { dopamine_gain: 0.138, scene: null }, cues: { f_cells_fore: 81 } })
  const { container } = render(<Verdict result={null} frame={0} />)
  const line = () => container.querySelector('.dot-line')!
  expect(line().classList.contains('off')).toBe(true)
  expect(line().querySelector('.q')).toBeNull()
  cleanup()
  useApp.setState({ state: { dopamine_gain: 0.138, scene: 'dot_right' },
    literature: { ribeiro2018: { short: 'Ribeiro et al. 2018' } } as never })
  const again = render(<Verdict result={null} frame={0} />)
  const l2 = again.container.querySelector('.dot-line')!
  expect(l2.classList.contains('off')).toBe(false)
  expect(l2.textContent).toContain('Model error: the moving target lowers song')
  fireEvent.click(screen.getByRole('button', { name: /Explain: Where the model is wrong/ }))
  expect(document.querySelector('a.cite[href="#/sources/paper/ribeiro2018"]')?.textContent).toBe('[1]')
  expect(document.body.textContent).not.toContain('a moving female raises courtship')
})

test('the card keeps the same lines whatever is set: answer, rate, label, dot line, one button (round 14)', () => {
  useApp.setState({ knobs, saved: [], state: { dopamine_gain: 0.138 }, cues: { f_cells_fore: 81 } })
  const shape = () => {
    const { container } = render(<Verdict result={null} frame={0} />)
    const c = container.querySelector('.verdict-card')!
    const out = [...c.children].map((e) => e.className)
    cleanup()
    return out
  }
  const first = shape()
  for (const state of [{ dopamine_gain: null }, { dopamine_gain: 0.138, scene: 'dot_left' }, { dopamine_gain: 0, lesions: ['p1'] }]) {
    useApp.setState({ state })
    expect(shape().map((c) => c.replace(' off', ''))).toEqual(first.map((c) => c.replace(' off', '')))
  }
})

test('the setup shows how this meeting differs from the study standard, inside the popover', () => {
  const full = { ...knobs, cues: [{ id: 'f_cells_fore', levels: [38, 81], unit: 'Hz above rest' }] } as unknown as Knobs
  useApp.setState({ knobs: full, saved: [], state: { dopamine_gain: 0.138 }, cues: { f_cells_fore: 81 } })
  render(<Verdict result={null} frame={0} />)
  const btn = screen.getByRole('button', { name: /Setup & details/ })
  expect(btn.getAttribute('aria-expanded')).toBe('false')
  fireEvent.click(btn)
  expect(screen.getByText(/standard meeting for this profile/)).toBeTruthy()
  expect(screen.queryByText('changed')).toBeNull()
  cleanup()
  useApp.setState({ state: { dopamine_gain: null, lesions: ['p1'] }, cues: { f_cells_fore: 38 } })
  render(<Verdict result={null} frame={0} />)
  fireEvent.click(screen.getByRole('button', { name: /Setup & details/ }))
  expect(screen.getAllByText('changed')).toHaveLength(3)
  expect(screen.getByText(/Unlike the study's standard meeting with Vera/)).toBeTruthy()
})

test('the card heads itself like the modules: code, title, one ? and a subtitle (shared look, 2026-12-02)', () => {
  const { container } = render(<Verdict result={null} frame={0} />)
  const mh = container.querySelector('.verdict-card .mh')!
  expect(mh).toBeTruthy()
  expect(mh.querySelector('.code')!.textContent).toBe('RESULT')
  expect(mh.querySelector('h3.mt')!.textContent).toBe('This meeting')
  expect(mh.querySelector('.ms')!.textContent).toBe('yes rate · this state')
  expect(mh.querySelector('.help, button')).toBeTruthy()
})
