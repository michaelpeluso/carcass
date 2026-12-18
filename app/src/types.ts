// Mirrors the JSON of src/flytrap/app/server.py (DEC-047). The front end displays these fields; it computes nothing
// about the model.

export interface Layout {
  idx: number[]
  xyz: number[] // flat x, y, z per soma, unit radius
  group: string[]
  nt: string[]
  side: string[] // MaleCNS somaSide: 'L', 'R', 'M' or ''
  groups: Record<string, number[]>
}

export interface SavedRow {
  file: string
  state: 'dopamine' | 'wiring'
  model: string
  condition: string
  profile: string
  point: number
  scene: string | null
  n: number
  /** Taps that said yes (the saved count; yes = k / n). */
  k: number
  yes: number | null
  ci_low: number | null
  ci_high: number | null
  p1_mean: number
  song_mean: number
  yes_seeds: number[]
  no_seeds: number[]
  singing_seeds: number[]
}

export interface StateKnob {
  id: 'dopamine_gain' | 'octopamine_lesion' | 'gaba_gain' | 'lesions' | 'scene'
  label: string
  ledger: string | null
  citation?: string
  values: (number | string | boolean | null)[]
  fitted?: number
  none_label?: string
  multi?: boolean
}

export interface CueKnob {
  id: string
  label: string
  ledger: string
  unit: string
  levels: number[]
}

export interface Knobs {
  state: StateKnob[]
  cues: CueKnob[]
  quickrate_taps: number
}

export interface MaleState {
  dopamine_gain?: number | null
  octopamine_lesion?: boolean
  gaba_gain?: number | null
  lesions?: string[]
  scene?: string | null
}

export type Cues = Record<string, number>

export interface EncounterResult {
  frames: { frame: number[]; neuron: number[]; count: number[] }
  frame_ms: number
  pre_frames: number
  n_frames: number
  groups: Record<string, number[]>
  transmitters: Record<string, number[]>
  yes: number | null
  already_singing: boolean
  song_onset_ms: number | null
  p1_spikes: number
  song_spikes: number
  window_spikes: number
  seed: number
  manifest: string
}

export interface QuickRate {
  n: number
  yes: number | null
  ci_low: number | null
  ci_high: number | null
  already_singing: number
  seeds: [number, number]
  manifest: string
}

export interface Status {
  engine: 'ready' | 'building' | 'offline'
  cached: [string, string, number][]
}

export interface Literature {
  short: string
  citation: string
  /** IEEE parts from the server (src/flytrap/app/info.py ieee_citation); null when the citation has another form. */
  ieee?: { authors: string; title: string; venue: string; details: string } | null
  doi: string | null
  url: string | null
  used_for: string | null
}

export interface LedgerRow {
  name: string
  group: string
  value: unknown
  sweep: unknown
  unit: string | null
  desc: string | null
  scaffold: string | null
  source: string | null
  note: string | null
  fitted: boolean
}

/** GET /api/reachability (src/flytrap/app/circuit.py): Phase 0.3's 3-hop reachability, one row per edge set x cue x target. */
export interface Reachability {
  hops: number; n_null: number; noise_threshold: number
  rows: { edges: string; source: string; n_source: number; target: string; hop: number; input_fraction: number;
    signed: number; null_mean: number; percentile: number }[]
}

export interface Neuron {
  idx: number
  bodyId: number
  type: string | null
  instance: string | null
  superclass: string | null
  somaSide: string | null
  consensus_nt: string | null
  fruDsx: string | null
  dimorphism: string | null
  synonyms: string | null
  hemibrainType: string | null
  statusLabel: string | null
}

export interface RunManifest {
  kind: string
  conditions: string[]
  ledger: Record<string, unknown>
  state: Record<string, unknown>
  cues: Record<string, number>
  seeds: number[]
  readout: string
  engine: string
  model_file: string
  time: string
  [k: string]: unknown
}

// The "Mind of the fly" page's payload (GET /api/mind; src/flytrap/app/mind.py). Field names mirror the server's.
export type MindCell = Omit<SavedRow, 'yes_seeds' | 'no_seeds' | 'singing_seeds'>

export interface MindPoint { a?: number; b?: number; p?: number; passes?: boolean | string; ratio?: number | null;
  ci?: [number, number] }

export interface MindItem { id: string; phenotype: string; source: string; reading?: string; scored?: boolean;
  passes: boolean | string; points: Record<string, MindPoint> }

export interface RuleFit {
  additive: { weights: Record<string, number>; held_out_loglik: number }
  veto: { require: string[]; veto: string[]; p_pass: number; p_fail: number; held_out_loglik: number }
  better: string
  /** Each rule's yes rate for every held-out mixture, computed by the server (ISS-031). */
  predicted: Record<string, { additive: number; veto: number }>
  scored?: boolean
}

export interface SdtTerm { change: number; ci: [number, number]; verdict: string }
export interface DecisionState {
  condition?: string
  points: Record<string, { sdt?: { c: SdtTerm; d: SdtTerm; base?: { d: number; c: number }; state?: { d: number; c: number } };
    saturated?: boolean; row?: string; reading?: string }>
}
export interface Synthesis { states: Record<string, { c: string; d: string; reweighting: string }>; readable: string[];
  moving: string[]; reading: string }
export interface DecisionSet { dopamine: DecisionState; octopamine: DecisionState; ethanol: unknown;
  synthesis: Record<string, Synthesis> }

export interface VisionTest {
  'TEST-VIS-GAIN': boolean
  lc10a_interaction: { interaction: number; ci: [number, number]; dot_effect_state: number; dot_effect_rest: number }
  song_interaction_z: { interaction: number; ci: [number, number] }
  'TEST-VIS-INIT': Record<string, { change_z: number; ci: [number, number]; reading: string; yes_dot: number;
    yes_empty: number }>
}

export interface MindPayload {
  h0: { cells: MindCell[]; test_cells: MindCell[]; calibration_items: MindItem[]; held_out: MindItem[] }
  h1: { cells: MindCell[]; train: string[]; test: string[]; points: Record<string, RuleFit>;
    wiring_points: Record<string, RuleFit> }
  h2: { cells: MindCell[]; items: MindItem[]; wiring_items: MindItem[]; neural: MindItem[]; p1a: MindItem[] }
  h3: { tested: false }
  h4: { sweep: { model: string; point_1: [number, number, number, number, number, number][] }; fit: { between: [number, number]; g: number } | null;
    sweep_has_cva_bypass: boolean; fly: { target: number; knockdown: number; no_dopamine: number; ratio: number }; item: MindItem }
  h5: { dopamine_state: DecisionSet; wiring: DecisionSet; smallest_change_z: number; fitted_gain: number;
    oa_item: MindItem; vision: VisionTest }
  /** Song per partner at the high cue rate on each rung, bare wiring to the fitted dopamine state (DEC-053). */
  ladder: LadderRung[]
  files: Record<string, string>
  /** Every count and difference the page prints, computed by the server (DLV-APP-01). */
  tally: { h0: { calibration_pass: number; calibration_n: number; held_out_fail: number; held_out_pass: number; held_out_n: number;
    held_out_fail_ids: string[] }; h1: { gap_point_1: number; zero_yes_low_n: number };
    h4: { points_passing: string[]; points_failing: string[] }; shuffled: { k: number; n: number }; pc1: { pass: number; n: number } }
}

export interface LadderRung {
  rung: 'm0' | 'm0a' | 'm1' | 'm2' | 'corrected' | 'dopamine'
  model: string
  file: string
  cells: { profile: string; n: number; k?: number; yes: number | null; singing?: number }[]
}

// ---- the dating page (plan Task 5, design B): shapes of src/flytrap/app/dating.py, dating_chat.py and the routes ----
export type Kind = 'highest' | 'typical' | 'middling' | 'low' | 'lowest' | 'mal_silenced'
export type Situation = 'none' | 'low_male' | 'full_male' | 'taken'
export interface Him { kind: Kind; seed: number; motivation: Kind; taps: number; matched: boolean }
export interface Her { step: number; scent: 'off' | 'low' | 'full'; taken: boolean }
export interface Change { female: number; scent: 'off' | 'low' | 'full'; taken: boolean; warmth: number }
export interface Meter { value: number; scaled: number }
export interface WhyNot { reason: 'mood' | 'scent' | 'luck'; chance: number; chance_if: { mood: number; scent: number } }
/** One cell of the saved grid as /api/dating/table sends it. */
export interface DatingCell { push: Meter; brake: Meter; arousal: Meter; chance: Meter; chance_range: [number, number]; why_not: WhyNot }
export interface DatingTable {
  cells: Record<string, DatingCell>; levels: Record<Kind, [string, string]>; fly: Record<Kind, string | null>
  female_hz: number[]; seeds: number; why: Record<WhyNot['reason'], { title: string; jokes: string[] }>
}
export interface DatingStatus { grid: boolean; faces: boolean; llm: boolean }
export interface FaceScore { percentile: number; step: number; n_ref: number; layer: 'women' | 'men' }
export interface Profile { name: string; bio: string }
export interface MaleOut extends Profile { him: Him; yes: boolean; why_not?: WhyNot }
export interface Suggestion { text: string; change: Change }
export interface Turn extends Profile {
  him: Him; her: Her; yes?: boolean; ended?: boolean; line: string; feeling: string; suggestions: Suggestion[]
  read?: { source: string; reason?: string }
}
export interface ChatLine { who: string; text: string; feeling: string }
