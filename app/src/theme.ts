// Page styles (2026-11-27: "a cleaner, more professional scientific feel"; both kept, swapped in the nav). Each
// style sets the chrome through
// CSS variables in theme.css (html[data-theme]) and the data colours here, which SVG, canvas and three.js need as
// plain hex. The data hues are the dataviz skill's validated categorical palette (light and dark steps), fixed per
// cell group so a group keeps its colour on every panel.
import { create } from 'zustand'

export type ThemeId = 'journal' | 'instrument'

export interface Palette {
  label: string
  groups: Record<string, string>       // courtship cell groups (Brain3D, CircuitStrip, meters, body maps)
  transmitters: Record<string, string> // whole-brain transmitter classes
  her: string                          // her body-map outline
  his: string                          // his body-map outline
  edge: string                         // excitatory / relay lines in the circuit strip
  inhibit: string                      // inhibitory lines
  relay: string                        // traced relays with no live group
  imaging: string                      // background of the brain and eye views (an imaging inset)
  somaBase: string                     // somas outside the courtship groups
  spike: string                        // a firing soma outside the courtship groups (on a dark imaging inset)
  // the dashboard's brain, drawn straight on the page: 'add' glows on a dark page; 'mix' fades each firing soma from
  // the page colour (paper) to its tint, so it shows on a light page
  stage: { spike: string; blend: 'add' | 'mix'; paper: string }
  p1Mark: string                       // P1's marks in the decision-cell raster (a dark inset in both styles; round 13)
}

const LIGHT = { blue: '#2a78d6', orange: '#eb6834', aqua: '#1baf7a', yellow: '#eda100', magenta: '#e87ba4',
  green: '#008300', violet: '#6250d6', red: '#e34948' }
const DARK = { blue: '#3987e5', orange: '#d95926', aqua: '#199e70', yellow: '#c98500', magenta: '#d55181',
  green: '#0ca30c', violet: '#9085e9', red: '#e66767' }

function scientific(h: typeof LIGHT, ink: string, grey: string) {
  return {
    groups: { f_cells_fore: h.blue, m_cells_fore: h.orange, gr32a_grn: h.yellow, or67d_orn: h.aqua, vab3: h.violet,
      mal: h.red, p1: ink, song_dn: h.green, lc10a: h.magenta, lplc2: grey },
    transmitters: { acetylcholine: h.blue, gaba: h.red, glutamate: h.yellow, dopamine: h.green, serotonin: h.violet,
      octopamine: h.magenta, histamine: h.aqua },
    inhibit: h.red,
  }
}

export const THEMES: Record<ThemeId, Palette> = {
  journal: {
    label: 'Journal (light)',
    ...scientific(LIGHT, '#1d1f23', '#7a8089'),
    her: '#5f6368', his: '#5f6368', edge: '#8a8f97', relay: '#8a8f97',
    imaging: '#101215', somaBase: '#4c525c', spike: '#f1e7cf',
    stage: { spike: DARK.orange, blend: 'mix', paper: '#f4f3ef' }, p1Mark: '#f2a541',
  },
  instrument: {
    label: 'Instrument (dark)',
    ...scientific(DARK, '#e3e6ea', '#8d96a1'),
    her: '#98a1ab', his: '#98a1ab', edge: '#6b737d', relay: '#6b737d',
    imaging: '#14171b', somaBase: '#46505c', spike: '#f1e7cf',
    stage: { spike: '#f1e7cf', blend: 'add', paper: '#000000' }, p1Mark: '#f2a541',
  },
}

const KEY = 'carcass.theme'
const OLD_KEY = 'flytrap.theme'   // before the rename (DEC-050): read once so a saved choice survives

function initial(): ThemeId {
  try {
    const t = localStorage.getItem(KEY) ?? localStorage.getItem(OLD_KEY)
    if (t && t in THEMES) return t as ThemeId
  } catch { /* no storage (tests) */ }
  return 'journal'
}

function apply(id: ThemeId) {
  if (typeof document !== 'undefined') document.documentElement.dataset.theme = id
}

export const useTheme = create<{ id: ThemeId; setTheme: (id: ThemeId) => void }>((set) => {
  const id = initial()
  apply(id)
  return {
    id,
    setTheme: (next) => {
      apply(next)
      try { localStorage.setItem(KEY, next) } catch { /* ignore */ }
      set({ id: next })
    },
  }
})

export const usePalette = (): Palette => THEMES[useTheme((s) => s.id)]
