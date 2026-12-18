import { create } from 'zustand'
import * as api from './api'
import type { Cues, EncounterResult, Knobs, LedgerRow, Literature, MaleState, QuickRate, SavedRow, Status } from './types'

const RERUN_MS = 400   // auto re-run waits this long after the last knob change
let rerunTimer: ReturnType<typeof setTimeout> | undefined

/** The given cue groups at the top of their documented range (the saved runs' sweep point 1). */
export function topLevels(knobs: Knobs, groups: string[]): Cues {
  return Object.fromEntries(groups.flatMap((g) => {
    const lv = knobs.cues.find((c) => c.id === g)?.levels
    return lv ? [[g, lv[lv.length - 1]]] : []
  }))
}

export interface AppState {
  state: MaleState
  cues: Cues
  seed: number
  latestRequest: number
  result: EncounterResult | null
  running: boolean
  error: string | null
  engine: Status['engine']
  saved: SavedRow[]
  knobs: Knobs | null
  literature: Record<string, Literature>
  ledger: LedgerRow[]
  frame: number
  playing: boolean
  speed: number
  autoRerun: boolean
  setPlayback: (p: Partial<Pick<AppState, 'frame' | 'playing' | 'speed' | 'autoRerun'>>) => void
  quick: QuickRate | null
  quickError: string | null
  quickBusy: boolean
  quickRequest: number
  quickRate: () => Promise<void>
  scheduleRerun: () => void
  reset: () => void
  setState: (s: Partial<MaleState>) => void
  setCues: (c: Cues) => void
  setSeed: (seed: number) => void
  nextRequest: () => number
  applyResult: (id: number, r: EncounterResult) => void
  refresh: () => Promise<void>
  meet: () => Promise<void>
  /** The visitor's guess before a meeting (round 11): ✕ = he won't court, ♥ = he will; compared with his choice. */
  guess: 'like' | 'nope' | null
  setGuess: (g: 'like' | 'nope' | null) => void
  /** The cues the latest meeting ran with (round 13): its decision is shown only while these are still the cues. */
  ranCues: Cues | null
  /** The brain state and seed it ran with (round 14): Play replays it only while nothing has changed since. */
  ranState: MaleState | null
  ranSeed: number | null
  /** The Glossary panel (DEC-055): open or not, the term a click asked for, and a count so a repeat click scrolls again. */
  glossary: { open: boolean; focus: string | null; n: number }
  openGlossary: (id?: string) => void
  closeGlossary: () => void
  toggleGlossary: () => void
}

/** True while the brain state, cues and seed are the ones the latest meeting ran with (round 14). */
export function sameRun(s: Pick<AppState, 'ranCues' | 'ranState' | 'ranSeed' | 'cues' | 'state' | 'seed'>): boolean {
  if (!s.ranState || !sameCues(s.ranCues, s.cues) || s.ranSeed !== s.seed) return false
  const norm = (m: MaleState) => JSON.stringify(Object.fromEntries(Object.entries(m)
    .filter(([, v]) => v !== undefined && !(Array.isArray(v) && v.length === 0) && v !== false)
    .map(([k, v]) => [k, Array.isArray(v) ? [...v].sort() : v]).sort()))
  return norm(s.ranState) === norm(s.state)
}

/** True while the current cues are the ones the latest meeting ran with. */
export function sameCues(a: Cues | null, b: Cues): boolean {
  if (!a) return false
  const ka = Object.keys(a).sort(), kb = Object.keys(b).sort()
  return ka.join() === kb.join() && ka.every((k) => a[k] === b[k])
}

const initial = {
  state: {} as MaleState,   // set from the ledger's knobs on first load (fitted dopamine, the virgin female)
  cues: {} as Cues,
  seed: 0,
  latestRequest: 0,
  result: null,
  running: false,
  error: null,
  engine: 'offline' as const,
  saved: [] as SavedRow[],
  knobs: null,
  literature: {} as Record<string, Literature>,
  ledger: [] as LedgerRow[],
  frame: 0,
  playing: false,
  speed: 0.125,
  autoRerun: false,
  quick: null,
  quickError: null,
  quickBusy: false,
  quickRequest: 0,
  guess: null as 'like' | 'nope' | null,
  ranCues: null as Cues | null,
  ranState: null as MaleState | null,
  ranSeed: null as number | null,
  glossary: { open: false, focus: null as string | null, n: 0 },
}

export const useApp = create<AppState>((set, get) => ({
  ...initial,
  reset: () => set({ ...initial }),
  setGuess: (guess) => set({ guess }),
  // opened at a term by a click on a page; opened plainly (nav button) it starts at the top
  openGlossary: (id) => { const g = get().glossary; set({ glossary: { open: true, focus: id ?? null, n: g.n + 1 } }) },
  closeGlossary: () => set({ glossary: { ...get().glossary, open: false } }),
  toggleGlossary: () => { const g = get().glossary; set({ glossary: { open: !g.open, focus: null, n: g.n } }) },
  setPlayback: (p) => set(p),
  // a change of fly invalidates any quick rate, shown or in flight
  setState: (s) => set({ state: { ...get().state, ...s }, quick: null, quickError: null,
    quickRequest: get().quickRequest + 1 }),
  setCues: (c) => set({ cues: c, quick: null, quickError: null, quickRequest: get().quickRequest + 1 }),
  quickRate: async () => {
    const id = get().quickRequest + 1
    set({ quickRequest: id, quickBusy: true, quickError: null })
    const { state, cues, seed } = get()
    try {
      const q = await api.postQuickRate({ state, cues, seed })
      if (id === get().quickRequest) set({ quick: q })
    } catch (e) {
      if (id === get().quickRequest) set({ quickError: String(e) })
    } finally {
      set({ quickBusy: false })
    }
  },
  scheduleRerun: () => {
    if (rerunTimer) clearTimeout(rerunTimer)
    rerunTimer = setTimeout(() => { rerunTimer = undefined; get().meet() }, RERUN_MS)
  },
  setSeed: (seed) => set({ seed }),
  nextRequest: () => {
    const id = get().latestRequest + 1
    set({ latestRequest: id })
    return id
  },
  applyResult: (id, r) => {
    if (id === get().latestRequest) set({ result: r, running: false, error: null, frame: 0, playing: true })
  },
  refresh: async () => {
    const { saved: have, knobs: haveKnobs, literature: haveLit, ledger: haveLedger } = get()
    const [status, saved, knobs, literature, ledger] = await Promise.allSettled([api.getStatus(),
      have.length ? Promise.resolve(have) : api.getSaved(), haveKnobs ? Promise.resolve(haveKnobs) : api.getKnobs(),
      Object.keys(haveLit).length ? Promise.resolve(haveLit) : api.getLiterature(),
      haveLedger.length ? Promise.resolve(haveLedger) : api.getLedger()])
    const loaded = knobs.status === 'fulfilled' ? knobs.value : get().knobs
    const first = !haveKnobs && loaded
    set({
      engine: status.status === 'fulfilled' ? status.value.engine : 'offline',
      saved: saved.status === 'fulfilled' ? saved.value : get().saved,
      knobs: loaded,
      literature: literature.status === 'fulfilled' ? literature.value : get().literature,
      ledger: ledger.status === 'fulfilled' ? ledger.value : get().ledger,
      ...(first ? { state: { dopamine_gain: loaded.state.find((k) => k.id === 'dopamine_gain')?.fitted ?? null },
        cues: topLevels(loaded, ['f_cells_fore']) } : {}),
    })
  },
  meet: async () => {
    const id = get().nextRequest()
    const { state, cues, seed } = get()
    set({ running: true, error: null, ranCues: cues, ranState: state, ranSeed: seed })
    try {
      get().applyResult(id, await api.postEncounter({ state, cues, seed }))
    } catch (e) {
      if (id === get().latestRequest) set({ running: false, error: String(e) })
    }
  },
}))
