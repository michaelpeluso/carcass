import { expect, test } from 'vitest'
import { lesionRows, lookupSaved } from './savedLookup'
import type { Knobs, SavedRow } from './types'

const knobs = {
  state: [{ id: 'dopamine_gain', fitted: 0.138 }],
  cues: [
    { id: 'f_cells_fore', levels: [38, 59.5, 81] },
    { id: 'm_cells_fore', levels: [38, 59.5, 81] },
    { id: 'gr32a_grn', levels: [3.75, 14.75] },
    { id: 'or67d_orn', levels: [10, 52.5] },
  ],
} as unknown as Knobs

const row = (file: string, state: 'dopamine' | 'wiring', condition: string, profile: string, point: number,
  yes: number, scene: string | null = null) => ({ file, state, condition, profile, point, yes, scene, n: 200 }) as SavedRow

const saved = [
  row('h2_lesions_m2_da_cva_f1', 'dopamine', 'baseline', 'virgin_female', 1, 0.442),
  row('calibration_m2_cva_da_fa', 'dopamine', 'baseline', 'virgin_female', 1, 0.462),
  row('calibration_m2_cva_fa', 'wiring', 'baseline', 'virgin_female', 1, 0.051),
  row('h2_lesions_m2_da_cva_f1', 'dopamine', 'lesion:p1', 'virgin_female', 1, 0),
  row('h1_combos_m2_cva_da_fa', 'dopamine', 'baseline', 'combo:f_cells_fore+gr32a_grn', 0, 0.02),
  row('dopamine_m2_cva_fa', 'wiring', 'edge_gain:mal->p1=0.0', 'virgin_female', 1, 0.56),
  row('test_vision_da', 'dopamine', 'baseline', 'virgin_female', 1, 0.13, 'dot_right'),
]

test('prefers the calibration file for a named profile', () => {
  expect(lookupSaved(saved, { dopamine_gain: 0.138 }, { f_cells_fore: 81 }, knobs)?.yes).toBe(0.462)
  expect(lookupSaved(saved, { dopamine_gain: null }, { f_cells_fore: 81 }, knobs)?.yes).toBe(0.051)
})

test('finds lesions, combos, gain zero and vision scenes', () => {
  expect(lookupSaved(saved, { dopamine_gain: 0.138, lesions: ['p1'] }, { f_cells_fore: 81 }, knobs)?.yes).toBe(0)
  expect(lookupSaved(saved, { dopamine_gain: 0.138 }, { f_cells_fore: 38, gr32a_grn: 3.75 }, knobs)?.yes).toBe(0.02)
  expect(lookupSaved(saved, { dopamine_gain: 0 }, { f_cells_fore: 81 }, knobs)?.yes).toBe(0.56)
  expect(lookupSaved(saved, { dopamine_gain: 0.138, scene: 'dot_right' }, { f_cells_fore: 81 }, knobs)?.yes).toBe(0.13)
})

test('returns null where no saved run matches', () => {
  expect(lookupSaved(saved, { dopamine_gain: 0.138 }, { f_cells_fore: 59.5 }, knobs)).toBeNull() // mid level
  expect(lookupSaved(saved, { dopamine_gain: 0.5 }, { f_cells_fore: 81 }, knobs)).toBeNull()
  expect(lookupSaved(saved, { dopamine_gain: 0.138, lesions: ['p1', 'mal'] }, { f_cells_fore: 81 }, knobs)).toBeNull()
  expect(lookupSaved(saved, { dopamine_gain: 0.138 }, { f_cells_fore: 81, gr32a_grn: 14.75 }, knobs)).toBeNull() // mixed points
})

test('the dopamine state is whatever gain the ledger calls fitted', () => {
  const k = { ...knobs, state: [{ id: 'dopamine_gain', fitted: 0.2 }] } as unknown as Knobs
  expect(lookupSaved(saved, { dopamine_gain: 0.2 }, { f_cells_fore: 81 }, k)?.yes).toBe(0.462)
  expect(lookupSaved(saved, { dopamine_gain: 0.138 }, { f_cells_fore: 81 }, k)).toBeNull()
})

test('lesionRows returns base and cut from the same lesion file', () => {
  const rows = [
    row('h2_lesions_m2_da_cva_f1', 'dopamine', 'baseline', 'virgin_female', 1, 0.442),
    row('h2_lesions_m2_da_cva_f1', 'dopamine', 'lesion:p1', 'virgin_female', 1, 0),
    row('h2_lesions_m2_cva_f1', 'wiring', 'lesion:mal', 'virgin_female', 1, 0.868),
    row('calibration_m2_cva_da_fa', 'dopamine', 'baseline', 'virgin_female', 1, 0.462),
  ]
  const p1 = lesionRows(rows, 'virgin_female', 'lesion:p1')
  expect(p1.base?.yes).toBe(0.442)
  expect(p1.cut?.yes).toBe(0)
})

test('lesionRows returns null cut when the lesion row is missing', () => {
  const rows = [row('h2_lesions_m2_da_cva_f1', 'dopamine', 'baseline', 'virgin_female', 1, 0.442),
    row('h2_lesions_m2_cva_f1', 'wiring', 'lesion:mal', 'virgin_female', 1, 0.868)]
  expect(lesionRows(rows, 'virgin_female', 'lesion:mal')).toEqual({ base: null, cut: null })
  expect(lesionRows(rows, 'or67d_female', 'lesion:p1')).toEqual({ base: null, cut: null })
})
