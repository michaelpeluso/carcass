import { afterEach, expect, test } from 'vitest'
import { cleanup, fireEvent, render } from '@testing-library/react'
import fixture from './fixture.json'
import type { MindPayload } from '../../types'
import RateDots from './RateDots'
import HeldOutPairs from './HeldOutPairs'
import ComboLattice from './ComboLattice'
import HeldOutFit from './HeldOutFit'
import LesionBars from './LesionBars'
import SpikeBars from './SpikeBars'
import GainCurve from './GainCurve'
import SdtPlane from './SdtPlane'
import VisionPanel from './VisionPanel'

const d = fixture as unknown as MindPayload
afterEach(cleanup)

test('RateDots: one filled and one hollow mark per partner profile', () => {
  const { container } = render(<RateDots cells={d.h0.cells} />)
  const profiles = new Set(d.h0.cells.filter((c) => c.state === 'dopamine').map((c) => c.profile))
  expect(container.querySelectorAll('[data-mark="dopamine"]').length).toBe(profiles.size)
  expect(container.querySelectorAll('[data-mark="wiring"]').length).toBe(profiles.size)
})

test('HeldOutPairs: one "fail" per failed item', () => {
  const { getAllByText } = render(<HeldOutPairs items={d.h0.held_out} />)
  expect(getAllByText('fail').length).toBe(d.h0.held_out.filter((i) => i.passes === false).length)
})

test('ComboLattice: 15 nodes and 5 dashed held-out rings', () => {
  const { container } = render(<ComboLattice cells={d.h1.cells} test={d.h1.test} />)
  expect(container.querySelectorAll('[data-node]').length).toBe(15)
  expect(container.querySelectorAll('[data-held-out]').length).toBe(5)
})

test("HeldOutFit: each tick draws the server's prediction (ISS-031: the browser computes nothing)", () => {
  const fit = d.h1.points['1']
  const { container } = render(<HeldOutFit cells={d.h1.cells} test={d.h1.test} fit={fit} />)
  for (const t of d.h1.test) for (const rule of ['additive', 'veto'] as const) {
    const tick = container.querySelector(`[data-combo="${t}"][data-rule="${rule}"]`)
    expect(Number(tick?.getAttribute('data-value'))).toBe(fit.predicted[t][rule])
  }
})

test("GainCurve: the band runs through the server's Wilson interval (ISS-031)", () => {
  const { container } = render(<GainCurve {...d.h4} />)
  const band = container.querySelector('[data-band]')
  const rows = [...d.h4.sweep.point_1].sort((p, q) => q[0] - p[0])
  expect(band?.getAttribute('data-hi')).toBe(rows.map((r) => r[5]).join(' '))
  expect(band?.getAttribute('data-lo')).toBe(rows.map((r) => r[4]).join(' '))
})

test('LesionBars: intact, P1 silenced and mAL silenced for each partner', () => {
  const { container } = render(<LesionBars cells={d.h2.cells} />)
  expect(container.querySelectorAll('[data-bar]').length).toBe(12)
})

test('SpikeBars: two bars per directional neural check', () => {
  const { container } = render(<SpikeBars neural={d.h2.neural} />)
  expect(container.querySelectorAll('[data-check]').length).toBeGreaterThanOrEqual(4)
})

test('SdtPlane: the unchanged square spans -smallest..+smallest', () => {
  const { container } = render(<SdtPlane dopamine_state={d.h5.dopamine_state} wiring={d.h5.wiring}
    smallest={d.h5.smallest_change_z} gain={d.h5.fitted_gain} />)
  const sq = container.querySelector('[data-unchanged]')
  expect(sq?.getAttribute('data-from')).toBe(String(-d.h5.smallest_change_z))
  expect(sq?.getAttribute('data-to')).toBe(String(d.h5.smallest_change_z))
})

test('GainCurve: says the sweep predates the cVA bypass, and marks the fitted point', () => {
  const { getByText } = render(<GainCurve {...d.h4} />)
  expect(getByText(/before the cVA bypass/)).toBeTruthy()
  expect(getByText(/fitted, not a test/)).toBeTruthy()
})

test('VisionPanel: dot and empty yes rates at both cue rates', () => {
  const { container } = render(<VisionPanel vision={d.h5.vision} />)
  expect(container.querySelectorAll('[data-bar]').length).toBe(4)
})

test('no hex colour literals in the figure components (themes use CSS variables)', () => {
  const files = import.meta.glob('./*.tsx', { query: '?raw', import: 'default', eager: true }) as Record<string, string>
  for (const [name, src] of Object.entries(files)) {
    if (name.endsWith('.test.tsx')) continue
    expect(src, name).not.toMatch(/#[0-9a-fA-F]{3,6}\b/)
  }
})

test('GainCurve: reports the item per cue rate and overall, never a bare pass', () => {
  const { container } = render(<GainCurve {...d.h4} />)
  const text = container.textContent ?? ''
  expect(text).toMatch(/high cue rate: pass/)
  expect(text).toMatch(/low cue rate: fail/)
  expect(text).toMatch(/item: not passed/)
})

test('SdtPlane: the dopamine-state label reads the fitted gain it is given', () => {
  const { container } = render(<SdtPlane dopamine_state={d.h5.dopamine_state} wiring={d.h5.wiring}
    smallest={d.h5.smallest_change_z} gain={0.123} />)
  expect(container.textContent).toMatch(/0\.123/)
  expect(container.textContent).not.toMatch(/0\.138/)
})

test('tooltips show the saved yes count k/n, not one rebuilt from the rate (ISS-031)', () => {
  const cell = d.h1.cells.find((c) => c.point === 1 && c.profile === d.h1.test[0])!
  cell.yes = 0.5   // a rate that disagrees with k: the tooltip must still print the saved k
  const { container } = render(<HeldOutFit cells={d.h1.cells} test={d.h1.test} fit={d.h1.points['1']} />)
  const tips = [...container.querySelectorAll('g')].map((g) => {   // the hover boxes (DEC-055)
    fireEvent.mouseMove(g, { clientX: 10, clientY: 10 })
    const t = document.querySelector('[role=tooltip]')?.textContent
    fireEvent.mouseLeave(g)
    return t
  })
  expect(tips.some((t) => t?.includes(`observed ${cell.k}/${cell.n}`)), tips.join(' | ')).toBe(true)
})

test("GainCurve: the fly's song ratio is the server's", () => {
  const { container } = render(<GainCurve {...d.h4} fly={{ ...d.h4.fly, ratio: 9.87 }} />)
  expect(container.textContent).toContain('9.9')
})
