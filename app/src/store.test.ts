import { beforeEach, describe, expect, test, vi } from 'vitest'
import { sameRun, useApp } from './store'
import * as api from './api'
import type { EncounterResult } from './types'

const result = (seed: number) => ({ seed, yes: 1 }) as unknown as EncounterResult

beforeEach(() => useApp.getState().reset())

describe('store', () => {
  test('test_stale_response_ignored', () => {
    const s = useApp.getState()
    const first = s.nextRequest()
    const second = s.nextRequest()
    s.applyResult(first, result(1))
    expect(useApp.getState().result).toBeNull()
    s.applyResult(second, result(2))
    expect(useApp.getState().result?.seed).toBe(2)
  })

  test('test_offline_banner', async () => {
    vi.spyOn(api, 'getStatus').mockRejectedValue(new Error('down'))
    vi.spyOn(api, 'getSaved').mockResolvedValue([{ file: 'f' } as never])
    await useApp.getState().refresh()
    expect(useApp.getState().engine).toBe('offline')
    expect(useApp.getState().saved.length).toBe(1)
  })
})

test('refresh fetches saved rates and knobs only until they have loaded', async () => {
  useApp.getState().reset()
  const saved = vi.spyOn(api, 'getSaved').mockResolvedValue([{ file: 'f' } as never])
  vi.spyOn(api, 'getKnobs').mockResolvedValue({ state: [], cues: [], quickrate_taps: 32 })
  vi.spyOn(api, 'getStatus').mockResolvedValue({ engine: 'ready', cached: [] })
  await useApp.getState().refresh()
  await useApp.getState().refresh()
  expect(saved).toHaveBeenCalledTimes(1)
  expect(useApp.getState().engine).toBe('ready')
})

test('first knobs set the default fly from the ledger: fitted dopamine and the virgin female at the top level', async () => {
  useApp.getState().reset()
  vi.spyOn(api, 'getStatus').mockResolvedValue({ engine: 'ready', cached: [] })
  vi.spyOn(api, 'getSaved').mockResolvedValue([{ file: 'f' } as never])
  vi.spyOn(api, 'getKnobs').mockResolvedValue({
    state: [{ id: 'dopamine_gain', fitted: 0.2 }], cues: [{ id: 'f_cells_fore', levels: [38, 70] }],
  } as never)
  await useApp.getState().refresh()
  expect(useApp.getState().state.dopamine_gain).toBe(0.2)
  expect(useApp.getState().cues).toEqual({ f_cells_fore: 70 })
})

test('sameRun: a meeting matches only its own brain state, cues and seed (round 14: Play turns into Re-run)', () => {
  const run = { ranCues: { f_cells_fore: 81 }, ranState: { dopamine_gain: 0.138, lesions: [] as string[] }, ranSeed: 0 }
  const now = { cues: { f_cells_fore: 81 }, state: { dopamine_gain: 0.138 }, seed: 0 }
  expect(sameRun({ ...run, ...now })).toBe(true)                    // an empty cut list equals no cuts
  expect(sameRun({ ...run, ...now, state: { dopamine_gain: null } })).toBe(false)
  expect(sameRun({ ...run, ...now, state: { dopamine_gain: 0.138, lesions: ['p1'] } })).toBe(false)
  expect(sameRun({ ...run, ...now, seed: 1 })).toBe(false)
  expect(sameRun({ ...run, ...now, cues: { f_cells_fore: 38 } })).toBe(false)
  expect(sameRun({ ...run, ranState: null, ...now })).toBe(false)
})
