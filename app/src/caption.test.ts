import { expect, test } from 'vitest'
import { buildCaption } from './caption'
import type { EncounterResult } from './types'

const PRE = 50
const series = (at: number | null, n = 100) => Array.from({ length: n }, (_, f) => (at !== null && f === at ? 3 : 0))
const run = (g: Record<string, number | null>, yes: number | null, onset: number | null): EncounterResult => ({
  frames: { frame: [], neuron: [], count: [] }, frame_ms: 10, pre_frames: PRE, n_frames: 100,
  groups: Object.fromEntries(Object.entries(g).map(([k, at]) => [k, series(at)])), transmitters: {}, yes,
  already_singing: yes === null, song_onset_ms: onset, p1_spikes: 0, song_spikes: 0, window_spikes: 0, seed: 0, manifest: '' })

test('orders first spikes after touch', () => {
  const r = run({ song_dn: PRE + 7, p1: PRE + 3, mal: PRE + 2, vab3: PRE + 0 }, 1, 70)
  const c = buildCaption(r, 99)
  expect(c.ticks.map((t) => [t.group, t.ms])).toEqual([['vab3', 0], ['mal', 20], ['p1', 30], ['song_dn', 70]])
  expect(c.text).toMatch(/first group to fire after touch is the go relay \(vAB3\), at \+0 ms/)
  expect(c.text).toMatch(/fired 70 ms after touch, so this is a yes/)
})

test('spikes before touch are not counted', () => {
  const r = run({ vab3: PRE - 3, mal: PRE + 4, p1: null, song_dn: null }, 0, null)
  expect(buildCaption(r, 99).ticks.map((t) => t.group)).toEqual(['mal'])
})

test('no downstream spike → says nothing reached the decision centre', () => {
  const r = run({ vab3: null, mal: null, p1: null, song_dn: null }, 0, null)
  const c = buildCaption(r, 99)
  expect(c.ticks).toEqual([])
  expect(c.text).toMatch(/Nothing reached the decision centre/)
  expect(c.text).toMatch(/No study group downstream/)
  expect(c.text).not.toMatch(/first group to fire/)
})

test('text never contains "wins"', () => {
  for (const [vab3, mal] of [[PRE, PRE + 1], [PRE + 1, PRE], [null, PRE], [PRE, null]] as const) {
    for (const f of [10, 60, 99]) {
      expect(buildCaption(run({ vab3, mal, p1: null, song_dn: null }, 0, null), f).text).not.toMatch(/wins|ahead|beat/i)
    }
  }
})

test('mid-run caption covers only what has happened so far', () => {
  const r = run({ vab3: PRE, mal: PRE + 2, p1: PRE + 3, song_dn: PRE + 7 }, 1, 70)
  const c = buildCaption(r, PRE + 2)
  expect(c.text).toMatch(/Then brake relay \(mAL\) \+20 ms\./)
  expect(c.text).not.toMatch(/decision centre|a yes/)
  expect(buildCaption(r, 10).text).toMatch(/Approaching/)
})

test('a run already singing is not scored', () => {
  expect(buildCaption(run({ vab3: PRE, mal: null, p1: PRE, song_dn: PRE }, null, null), 99).text).toMatch(/not scored/)
})
