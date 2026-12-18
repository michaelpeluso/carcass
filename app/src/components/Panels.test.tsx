import { afterEach, expect, test } from 'vitest'
import { cleanup, render, screen } from '@testing-library/react'
import { StateKnobs } from './Panels'
import { useApp } from '../store'
import type { Knobs } from '../types'

afterEach(() => { cleanup(); useApp.getState().reset() })

test('markers show the fitted tag on the dopamine knob', () => {
  useApp.setState({
    knobs: {
      cues: [],
      state: [
        { id: 'dopamine_gain', label: 'Dopamine', ledger: 'dopamine.inhibition_gain', citation: 'zhang2018',
          values: [null, 0, 0.138, 1], fitted: 0.138, none_label: 'wiring alone' },
        { id: 'gaba_gain', label: 'GABA', ledger: 'ethanol.gaba_gain_points', values: [null, 0.8], none_label: 'sober' },
      ],
    } as unknown as Knobs,
    state: { dopamine_gain: 0.138 },
  })
  render(<StateKnobs />)
  const dop = screen.getByRole('slider', { name: 'Dopamine' })
  expect(dop.getAttribute('aria-valuetext')).toBe('0.138 fit')
  expect(dop.querySelectorAll('i.fit')).toHaveLength(1)
  expect(screen.queryByText(/a naive male/)).toBeNull()   // round 14: the explanation lives in the panel's "?" 
  expect(screen.getByRole('radio', { name: '1' }).getAttribute('aria-checked')).toBe('true')   // GABA: sober
})

test('the knob names the fitted value only when it is at it (no note line under it, round 14)', () => {
  useApp.setState({
    knobs: { cues: [], state: [
      { id: 'dopamine_gain', label: 'Dopamine', ledger: 'dopamine.inhibition_gain', citation: 'zhang2018',
        values: [null, 0, 0.138, 1], fitted: 0.138, none_label: 'wiring alone' },
      { id: 'gaba_gain', label: 'GABA', ledger: 'ethanol.gaba_gain_points', values: [null, 0.8], none_label: 'sober' },
    ] } as unknown as Knobs,
    state: { dopamine_gain: 1 },
  })
  render(<StateKnobs />)
  expect(screen.getByRole('slider', { name: 'Dopamine' }).getAttribute('aria-valuetext')).toBe('1')
  expect(document.querySelector('.ctl-note')).toBeNull()
})
