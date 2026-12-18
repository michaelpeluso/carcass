// The dating page's lookups into /api/dating/table (plan Task 5, design B): every rate the page draws is a cell the
// server sent; nothing here computes one. Shared through context, with the names and bios the routes send.
import { createContext, useContext } from 'react'
import type { DatingCell, DatingTable, Her, Him, Kind, Profile, Situation } from '../../types'

export const LADDER: Kind[] = ['highest', 'typical', 'middling', 'low', 'lowest']   // his mood, keenest first
// his mood in plain words, from his mating drive (Zhang 2018's dopamine levels; "worn out" is the sated male)
export const MOOD: Record<Kind, string> = { highest: 'very eager', typical: 'eager', middling: 'lukewarm', low: 'tired',
  lowest: 'worn out', mal_silenced: 'no brakes' }

export const keyOf = (h: Him) => `${h.kind}-${h.seed}`
/** As dating.situation: full male scent outranks taken; taken carries low male scent. */
export const situation = (her: Her): Situation =>
  her.scent === 'full' ? 'full_male' : her.taken ? 'taken' : her.scent === 'low' ? 'low_male' : 'none'
/** His mood 0..1 along the ladder (dating.motivation_scaled / 100); mAL-silenced males carry the typical male's. */
export const moodLevel = (h: Him) => 1 - LADDER.indexOf(h.motivation === 'mal_silenced' ? 'typical' : h.motivation) / (LADDER.length - 1)

export const cellOf = (t: DatingTable, kind: Kind, her: Her, step = her.step): DatingCell =>
  t.cells[`${kind}|${situation(her)}|${step}`]
/** Chance of a yes per try for every mood (rows) and scent step (columns) in her situation. */
export const chanceGrid = (t: DatingTable, her: Her) =>
  LADDER.map((k) => t.female_hz.map((_, i) => cellOf(t, k, her, i + 1).chance.value))

/** His meters now: his cell, and whether he sang on his last try. */
export type Meters = DatingCell & { singing: boolean }
export const metersOf = (t: DatingTable, him: Him, her: Her, singing = false): Meters => ({ ...cellOf(t, him.motivation, her), singing })

export const TableContext = createContext<DatingTable | null>(null)
export function useTable(): DatingTable {
  const t = useContext(TableContext)
  if (!t) throw new Error('the dating table is not loaded')
  return t
}
export const ProfileContext = createContext<Record<string, Profile>>({})
export const useProfile = (h: Him): Profile => useContext(ProfileContext)[keyOf(h)] ?? { name: '…', bio: '' }
