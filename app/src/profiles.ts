// Joke profile copy for cue sets (scaffold C7: labels only; the model knows nothing but the cues and their rates).
import type { Cues, MaleState } from './types'

export const CUE_SHORT: Record<string, string> = {
  f_cells_fore: 'female pheromone',
  m_cells_fore: 'male pheromone',
  gr32a_grn: 'bitter male mark',
  or67d_orn: 'cVA',
}

// photos: AI-generated illustrations (fiction, like names and bios), matched to each bio (round 12).
export interface NamedProfile { cues: string[]; key: string; name: string; age: string; bio: string; photos: string[]
  blurb: string }   // blurb: the picker's one-line summary of the cue set (round 13)

// Bios checked against the cue sets 2026-11-27: F cells respond to 7,11-HD (Toda et al. 2012); M cells to the male
// mix of 7-tricosene and cVA (Kallman et al. 2015).
export const NAMED: NamedProfile[] = [
  { cues: ['f_cells_fore'], key: 'virgin_female', name: 'Vera', age: '2 days',
    bio: 'Just eclosed. Love my perfume. Looking for a singer.',
    photos: ['/profiles/marla-1.jpg'], blurb: 'virgin female with her own pheromone only' },
  { cues: ['f_cells_fore', 'or67d_orn'], key: 'or67d_female', name: 'Olive', age: '3 days',
    bio: 'Single now, but it\'s complicated.', photos: ['/profiles/vera-1.jpg'],
    blurb: 'virgin female carrying a touch of male cVA' },
  { cues: ['f_cells_fore', 'gr32a_grn', 'm_cells_fore', 'or67d_orn'], key: 'mated_female', name: 'Marla', age: '5 days',
    bio: 'Not serious, looking for a rebound.', photos: ['/profiles/olive-1.jpg'],
    blurb: 'recently mated female carrying male scents' },
  { cues: ['gr32a_grn', 'm_cells_fore', 'or67d_orn'], key: 'male', name: 'Max', age: '4 days',
    bio: 'Male. Here for the vibes. Please don\'t sing at me.', photos: ['/profiles/milo-1.jpg'],
    blurb: 'another male with male pheromones and the bitter mark' },
]

/** The phone's swipe order (the study's four named profiles). */
export const PROFILE_ORDER = ['virgin_female', 'or67d_female', 'mated_female', 'male'] as const

export function profileFor(cues: Cues) {
  const on = Object.keys(cues).sort()
  const hit = NAMED.find((p) => p.cues.join() === on.join())
  if (hit) return hit
  if (!on.length) return { key: 'no_cue', name: 'Nobody', age: '-', bio: 'An empty arena. Nothing to smell or taste.', photos: [] as string[] }
  return { key: 'combo', name: 'Mystery fly', age: '?', photos: ['/profiles/mystery-1.jpg'],
    bio: `A custom mix: ${on.map((c) => CUE_SHORT[c] ?? c).join(', ')}.` }
}

export function maleMood(state: MaleState, fitted?: number): string {
  const g = state.dopamine_gain
  const parts: string[] = []
  if (g === null || g === undefined) parts.push('all wiring, no chemistry')
  else if (g === 0) parts.push('maximum drive (no mAL brake on P1)')
  else if (fitted !== undefined && Math.abs(g - fitted) < 1e-6) parts.push('a normal, eager male (fitted dopamine)')
  else parts.push(`dopamine brake at ${g}`)
  if (state.octopamine_lesion) parts.push('octopamine output cut')
  if (state.gaba_gain) parts.push(`GABA x${state.gaba_gain} (ethanol-like)`)
  const name: Record<string, string> = { p1: 'P1', mal: 'mAL', antenna: 'antennal' }
  for (const l of state.lesions ?? []) parts.push(`${name[l] ?? l} output cut`)
  return parts.join(' · ')
}
