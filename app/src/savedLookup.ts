// Find the saved 200-tap cell that matches the dashboard's fly, if one was run (C7: dateability comes from saved runs
// or from a live batch with its n). This is a lookup, not a model computation.
import type { Cues, Knobs, MaleState, SavedRow } from './types'

const NAMED: Record<string, string> = {
  f_cells_fore: 'virgin_female',
  'f_cells_fore,or67d_orn': 'or67d_female',
  'f_cells_fore,gr32a_grn,m_cells_fore,or67d_orn': 'mated_female',
  'gr32a_grn,m_cells_fore,or67d_orn': 'male',
}
const FILE_ORDER = ['calibration', 'test_vision', 'h1_combos', 'h2_lesions', 'dopamine', 'octopamine', 'ethanol', 'antenna']

function point(cues: Cues, knobs: Knobs): 0 | 1 | null {
  let pt: 0 | 1 | null = null
  for (const [id, rate] of Object.entries(cues)) {
    const lv = knobs.cues.find((c) => c.id === id)?.levels
    if (!lv) return null
    const here = Math.abs(rate - lv[0]) < 1e-6 ? 0 : Math.abs(rate - lv[lv.length - 1]) < 1e-6 ? 1 : null
    if (here === null || (pt !== null && here !== pt)) return null
    pt = here
  }
  return pt
}

function stateAndCondition(state: MaleState, fitted: number | undefined): [string, string] | null {
  const changes: string[] = []
  if (state.octopamine_lesion) changes.push('lesion:octopamine')
  if (state.gaba_gain) changes.push(`transmitter_gain:gaba=${state.gaba_gain}`)
  for (const l of state.lesions ?? []) changes.push(`lesion:${l}`)
  const g = state.dopamine_gain ?? null
  if (g === 0) return changes.length ? null : ['wiring', 'edge_gain:mal->p1=0.0']
  if (changes.length > 1) return null
  const condition = changes[0] ?? 'baseline'
  if (g === null) return ['wiring', condition]
  if (fitted !== undefined && Math.abs(g - fitted) < 1e-6) return ['dopamine', condition]
  return null
}

/** The saved held-out vision cells for the virgin female at sweep point 1: yes rate with no scene vs the moving dot. */
export function dotEffect(saved: SavedRow[], state: 'dopamine' | 'wiring'): { empty: number; dot: number } | null {
  const file = state === 'dopamine' ? 'test_vision_da' : 'test_vision'
  const cell = (scene: string) => saved.find((r) => r.file === file && r.scene === scene &&
    r.profile === 'virgin_female' && r.point === 1 && r.condition === 'baseline')?.yes
  const empty = cell('empty')
  const dot = cell('dot_right')
  return empty == null || dot == null ? null : { empty, dot }
}

export function lookupSaved(saved: SavedRow[], state: MaleState, cues: Cues, knobs: Knobs): SavedRow | null {
  const on = Object.keys(cues)
  const order = knobs.cues.map((c) => c.id)
  const pt = on.length ? point(cues, knobs) : 0
  const fitted = knobs.state.find((k) => k.id === 'dopamine_gain')?.fitted
  const sc = stateAndCondition(state, fitted)
  if (pt === null || sc === null) return null
  const sorted = [...on].sort()
  const names = [NAMED[sorted.join()], on.length ? 'combo:' + order.filter((id) => id in cues).join('+') : 'no_cue']
  const scene = state.scene ?? null
  const hits = saved.filter((r) => r.state === sc[0] && r.condition === sc[1] && names.includes(r.profile) &&
    r.point === pt && (r.scene ?? null) === scene)
  const rank = (r: SavedRow) => {
    const i = FILE_ORDER.findIndex((p) => r.file.startsWith(p))
    return i < 0 ? FILE_ORDER.length : i
  }
  hits.sort((a, b) => rank(a) - rank(b))
  return hits[0] ?? null
}

/** The saved rates for a documented cut and its uncut baseline, from the same lesion file: dopamine state, sweep
 * point 1, no scene, exact profile. Either is null when that row was not run (Try it then shows no rate). */
export function lesionRows(saved: SavedRow[], profile: string, lesion: string): { base: SavedRow | null; cut: SavedRow | null } {
  const match = (r: SavedRow, condition: string) => r.state === 'dopamine' && r.point === 1 && (r.scene ?? null) === null &&
    r.profile === profile && r.condition === condition && r.file.startsWith('h2_lesions')
  const cut = saved.find((r) => match(r, lesion)) ?? null
  const base = cut ? saved.find((r) => r.file === cut.file && match(r, 'baseline')) ?? null : null
  return { base, cut }
}
