// Tests for the final review's findings (I1-I3, hard-coded numbers).
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { act, cleanup, fireEvent, render, renderHook, screen } from '@testing-library/react'
import { useApp } from './store'
import * as api from './api'
import { usePlayer } from './components/Panels'
import Verdict from './components/Verdict'
import { dotEffect } from './savedLookup'
import { phaseLabel } from './playback'
import type { EncounterResult, Knobs, QuickRate, SavedRow } from './types'

const enc = (seed: number) => ({ seed, n_frames: 100, frame_ms: 10, pre_frames: 50, groups: {}, transmitters: {},
  frames: { frame: [], neuron: [], count: [] } }) as unknown as EncounterResult

beforeEach(() => useApp.getState().reset())
afterEach(() => { cleanup(); vi.useRealTimers(); vi.restoreAllMocks() })

test('I1: a new encounter that arrives mid-playback starts from its first frame', () => {
  vi.useFakeTimers({ toFake: ['requestAnimationFrame', 'cancelAnimationFrame', 'performance'] })
  renderHook(() => usePlayer())
  act(() => { useApp.getState().applyResult(useApp.getState().nextRequest(), enc(1)) })
  act(() => { vi.advanceTimersByTime(2000) })                // 2 s wall at 0.125x = 250 ms of model time
  expect(useApp.getState().frame).toBeGreaterThan(15)
  act(() => { useApp.getState().applyResult(useApp.getState().nextRequest(), enc(2)) })
  act(() => { vi.advanceTimersByTime(50) })
  expect(useApp.getState().frame).toBeLessThan(3)
})

test('I2: a quick rate that returns after the fly changed is dropped, and errors are shown', async () => {
  let resolve: (q: QuickRate) => void = () => undefined
  vi.spyOn(api, 'postQuickRate').mockImplementation(() => new Promise((r) => { resolve = r }))
  useApp.setState({ cues: { f_cells_fore: 81 } })
  const pending = useApp.getState().quickRate()
  useApp.getState().setCues({ f_cells_fore: 38 })
  resolve({ n: 32, yes: 0.5 } as QuickRate)
  await pending
  expect(useApp.getState().quick).toBeNull()
  vi.spyOn(api, 'postQuickRate').mockRejectedValue(new Error('422 off grid'))
  await useApp.getState().quickRate()
  expect(useApp.getState().quickError).toMatch(/422/)
})

test('I3: auto re-run waits for the knobs to settle and runs once', () => {
  vi.useFakeTimers()
  const meet = vi.spyOn(useApp.getState(), 'meet').mockResolvedValue(undefined)
  useApp.setState({ meet })
  useApp.getState().scheduleRerun()
  vi.advanceTimersByTime(200)
  useApp.getState().scheduleRerun()
  vi.advanceTimersByTime(200)
  useApp.getState().scheduleRerun()
  vi.advanceTimersByTime(500)
  expect(meet).toHaveBeenCalledTimes(1)
})

test('the dot effect is read from the saved vision rows, not typed in', () => {
  const r = (file: string, scene: string, yes: number) =>
    ({ file, scene, yes, profile: 'virgin_female', point: 1, condition: 'baseline' }) as SavedRow
  const saved = [r('test_vision_da', 'empty', 0.4), r('test_vision_da', 'dot_right', 0.1), r('test_vision', 'empty', 0.05),
    r('test_vision', 'dot_right', 0.02)]
  expect(dotEffect(saved, 'dopamine')).toEqual({ empty: 0.4, dot: 0.1 })
  expect(dotEffect(saved, 'wiring')).toEqual({ empty: 0.05, dot: 0.02 })
  expect(dotEffect([], 'dopamine')).toBeNull()
})

test('the contact clock comes from the encounter, not a typed 500', () => {
  const r = { ...enc(0), pre_frames: 40, frame_ms: 10 } as EncounterResult
  expect(phaseLabel(r, 10)).toBe('approach -300 ms')
  expect(phaseLabel(r, 45)).toBe('contact 50 ms')
})

test('the quick-rate button names the ledger tap count', () => {
  useApp.setState({ knobs: { state: [], cues: [], quickrate_taps: 16 } as unknown as Knobs, saved: [] })
  render(<Verdict result={null} frame={0} />)
  fireEvent.click(screen.getByRole('button', { name: /Setup & details/ }))   // round 14: details open in a popover
  expect(screen.getByText('Quick rate (16 taps)')).toBeTruthy()
})
