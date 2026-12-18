// Every source the dashboard cites, in one place (DEC-047; 2026-11-27: "everything technical should have a ?
// icon that also lists a link to the source it came from"). Each panel has ONE "?" (PanelHelp) whose items link to
// the in-app Sources page (#/sources/...), which shows the entry as the project lists it (literature catalogue,
// ledger, result file, run manifest) and links on to the DOI or the raw data.
//
// CLAIMS holds every sentence the screen makes about the fly, with where it was checked: in the local PDF or, for a
// paper not in the library, in its open full text online (the 'where' names it). A claim that could not be checked
// says 'not checked'. ROLES gives each study group its plain label (plain first, scientific second) and, once
// checked, its role sentence.

export type GroupId = 'f_cells_fore' | 'm_cells_fore' | 'gr32a_grn' | 'or67d_orn' | 'vab3' | 'mal' | 'p1' |
  'song_dn' | 'lc10a' | 'lplc2'

export type SourceRef = { paper: string } | { ledger: string } | { result: string } | { run: 'current' } |
  { fiction: true }

export type MindPanelId = 'mindQ1' | 'mindQ2' | 'mindQ3' | 'mindQ4' | 'mindQ5'
/** The Mind of the fly page's five questions, in the order of its argument (DEC-053, 2026-11-30). */
export const MIND_PANELS: MindPanelId[] = ['mindQ1', 'mindQ2', 'mindQ3', 'mindQ4', 'mindQ5']

export type PanelId = 'phone' | 'senses' | 'eye' | 'brainSettings' | 'brain' | 'flow' | 'verdict' | 'activity' |
  'goBrake' | 'raster' | 'messengers' | 'caption' | 'inspect' | 'dotError' | MindPanelId

export interface HelpItem { label: string; plain: string; refs: SourceRef[] }
export interface PanelHelpText { title: string; intro: string; items: HelpItem[] }

const base = (path: string) => path.split(/[\\/]/).pop() ?? path

export function sourceHref(ref: SourceRef, runManifest?: string | null): string {
  if ('paper' in ref) return `#/sources/paper/${ref.paper}`
  if ('ledger' in ref) return `#/ledger/${ref.ledger}`   // the Ledger page (round 11)
  if ('result' in ref) return `#/sources/result/${ref.result}`
  if ('run' in ref) return runManifest ? `#/sources/run/${base(runManifest)}` : '#/sources/run'
  return '#/sources/fiction'
}

/** The Sources-page anchor id of an entry: kind + key, safe for an HTML id. */
export const anchorId = (kind: string, key: string) => `src-${kind}-${key.replace(/[^\w.-]/g, '_')}`

export interface Claim { id: string; text: string; paper: string; where: string; checked: string | 'not checked' }

// Checked in the PDFs in docs/papers/ (pdftotext), not quoted from memory.
export const CLAIMS: Claim[] = [
  { id: 'toda-f-cells', paper: 'toda2012', where: 'Summary', checked: '2026-12-08',
    text: 'Foreleg ppk23 taste neurons respond to the female pheromone 7,11-HD, and their activity is required for males to court females robustly.' },
  { id: 'kallman-m-cells', paper: 'kallman2015', where: 'Results, Fig. 1', checked: '2026-12-08',
    text: 'M cells, the ppk23 foreleg cells without ppk25, respond to male pheromones, and activating them lowers the wing extension rate.' },
  { id: 'miyamoto-gr32a', paper: 'miyamoto2008', where: 'abstract', checked: '2026-12-08',
    text: 'Males lacking the Gr32a receptor court males and mated females, so Gr32a detects a pheromone that inhibits courtship.' },
  { id: 'kurtovic-or67d', paper: 'kurtovic2007', where: 'abstract', checked: '2026-12-08',
    text: 'The male pheromone cVA acts through the Or67d receptor, and males lacking Or67d court other males.' },
  { id: 'kallman-f-m-mal', paper: 'kallman2015', where: 'abstract', checked: '2026-11-27',
    text: 'Female-sensing (F) and male-sensing (M) foreleg cells both activate mAL, which inhibits P1.' },
  { id: 'clowney-f-vab3', paper: 'clowney2015', where: 'Results, vAB3 and P1 sections (Figs. 2-3)', checked: '2026-11-29',
    text: 'Foreleg female-pheromone cells activate vAB3, ascending nerve-cord neurons that excite P1 ' +
      '(and mAL). Kallman et al. 2015 describe an F-cell-driven nerve-cord class that excites P1 under another name, PPN1.' },
  { id: 'koganezawa-gr32a-mal', paper: 'koganezawa2010', where: 'abstract', checked: '2026-11-27',
    text: 'Gr32a taste-cell terminals contact mAL in the subesophageal ganglion.' },
  { id: 'kallman-mal-silence', paper: 'kallman2015', where: 'Fig. 5D legend', checked: '2026-11-27',
    text: 'Silencing mAL makes males court other males (chaining).' },
  { id: 'zhang-dopamine', paper: 'zhang2018', where: 'summary', checked: '2026-11-27',
    text: 'A motivating dopamine signal makes P1 less sensitive to the inhibition each tap evokes.' },
  { id: 'zhang-mal-silence', paper: 'zhang2018', where: 'Results (Figs. 2F, S2C)', checked: '2026-11-27',
    text: 'Silencing mAL strongly promotes courtship toward females.' },
  { id: 'vp-p1-song', paper: 'vonphilipsborn2011', where: 'Results, P1 section (Fig. 2H)', checked: '2026-11-27',
    text: 'P1 activity is necessary and sufficient to trigger song.' },
  { id: 'vp-pip10-song', paper: 'vonphilipsborn2011', where: 'Results, pIP10 section', checked: '2026-11-27',
    text: 'pIP10, a descending neuron, is necessary and sufficient to trigger song.' },
  { id: 'vp-p1-pip10', paper: 'vonphilipsborn2011', where: 'Discussion', checked: '2026-11-27',
    text: 'pIP10 most likely gets some of its input from P1 (proposed, not shown).' },
  { id: 'vp-silence', paper: 'vonphilipsborn2011', where: 'Discussion', checked: '2026-11-27',
    text: 'Silencing small sets of neurons that include P1 sharply reduces song.' },
  { id: 'clowney-cva', paper: 'clowney2015', where: 'Results (Fig. 6A-C; smells alone, Fig. 5A-C)', checked: '2026-11-29',
    text: 'Or67d cells feed DA1 projection neurons, which reach excitatory (DC1) and inhibitory (LC1) ' +
      'lateral-horn neurons whose projections overlap P1. Smells alone, cVA included, do not excite P1.' },
  { id: 'clowney-antenna', paper: 'clowney2015', where: 'Results (Fig. 5D-F)', checked: '2026-11-27',
    text: 'Removing the antennae raised P1 responses to mated females, not to virgin females.' },
  { id: 'certel-octopamine', paper: 'certel2007', where: 'abstract', checked: '2026-11-27',
    text: 'Males with no or low octopamine court both males and females.' },
  { id: 'hoopfer-p1-state', paper: 'hoopfer2015', where: 'abstract', checked: '2026-11-27',
    text: 'P1 neurons promote a persistent internal state that facilitates both courtship and aggression.' },
  { id: 'ribeiro-lc10', paper: 'ribeiro2018', where: 'highlights', checked: '2026-11-27',
    text: 'Males rely on LC10 neurons for directed courtship, as they are essential for tracking a fly-size moving object.' },
  { id: 'ache-lplc2', paper: 'ache2019', where: 'highlights', checked: '2026-11-27',
    text: 'LPLC2 and LC4 are the main direct visual inputs to the giant-fibre escape neuron, and LPLC2 input encodes looming size.' },
  { id: 'berg-superclass', paper: 'berg2026', where: 'Methods, Annotations: Superclass', checked: '2026-11-27',
    text: 'Superclasses group neurons by where they sit and where they send signals (intrinsic, projection, ascending, ' +
      'descending, sensory, motor, efferent, endocrine).' },
  { id: 'klapoetke-lplc2', paper: 'klapoetke2017', where: 'abstract; Results (Fig. 2d-g), open full text PMC7457385',
    checked: '2026-11-28', text: 'LPLC2 responds to dark looming objects and not to wide-field motion.' },
  { id: 'roberto-ethanol', paper: 'roberto2003', where: 'abstract; Results, evoked IPSCs (161% at 44 mM), open full text PMC149957',
    checked: '2026-11-28', text: 'Ethanol enlarges evoked GABA-A synaptic currents (rat central amygdala, with no fly measurement).' },
  { id: 'schretter-tutua', paper: 'schretter2025', where: 'Fig. 1 legend; Results (Fig. 5a,d; Fig. 6c), open full text PMC11735400',
    checked: '2026-11-28', text: 'The wiring predicts TuTuA_2 inhibits LC10a (not tested directly), and its activity falls when a male starts courting.' },
  { id: 'kohl-da1', paper: 'kohl2013', where: 'Results (Figs. 1J-M, 3E-H), open full text PMC3898676',
    checked: '2026-11-28', text: 'Male lateral-horn aSP-f neurons get direct DA1 input, and about half of them fire to cVA, narrowly tuned to it.' },
  // The Mind of the fly page (checked in Task 5 of the Mind page plan).
  { id: 'kurtovic-or67d-male', paper: 'kurtovic2007', where: 'abstract; Fig. 2b legend', checked: '2026-11-28',
    text: 'Males lacking Or67d court other males more.' },
  { id: 'miyamoto-gr32a-male', paper: 'miyamoto2008', where: 'abstract; Fig. 2b, 3a legends', checked: '2026-11-28',
    text: 'Males lacking Gr32a court other males.' },
  { id: 'miyamoto-gr32a-mated', paper: 'miyamoto2008', where: 'abstract; Fig. 2c legend', checked: '2026-11-28',
    text: 'Males lacking Gr32a court mated females more.' },
  { id: 'zhang-table-s1', paper: 'zhang2018', where: 'Table S1 rows 1, 36, 38', checked: '2026-11-28',
    text: 'Fitted courtship probability per tap is 44.2% in wild-type males, 4.4% in DopR2 mutants, and 41.2% in DopR2 ' +
      'mutants with mAL inhibition of P1 knocked down (P1-B>pHCl).' },
  { id: 'clowney-p1-male', paper: 'clowney2015', where: 'Results (Fig. 1G-I)', checked: '2026-11-28',
    text: 'Touching a female strongly excites P1, while touching a male barely does.' },
  { id: 'clowney-cva-p1', paper: 'clowney2015', where: 'Results (Fig. 6G)', checked: '2026-11-28',
    text: 'cVA lowers P1\'s response to a female.' },
  { id: 'clowney-antenna-mated', paper: 'clowney2015', where: 'Results (Fig. 5D-F)', checked: '2026-11-28',
    text: 'Removing the antennae raises P1\'s response to mated females.' },
  { id: 'kallman-p1-female', paper: 'kallman2015', where: 'Fig. 2B legend', checked: '2026-11-28',
    text: 'Driving the female-sensing F cells alone activates P1.' },
  { id: 'hoopfer-p1a', paper: 'hoopfer2015', where: 'Results (Fig. 3A, 3D)', checked: '2026-11-28',
    text: 'Weak P1a activation gives little wing extension, whereas strong activation gives robust extension.' },
  { id: 'hindmarsh-gain', paper: 'hindmarshsten2021', where: 'Results (Extended Data Fig. 10b-h)', checked: '2026-11-28',
    text: 'P1 activation amplifies LC10a\'s responses to moving visual targets.' },
  { id: 'ribeiro-blind', paper: 'ribeiro2018', where: 'Results (Fig. S1I)', checked: '2026-11-28',
    text: 'In visually impaired males, fully blind ones included, wing-extension frequency is only mildly affected, if at all.' },
  { id: 'stadele-lplc2', paper: 'stadele2020', where: 'Results (Fig. 1D), open full text PMC7343589', checked: '2026-11-29',
    text: 'LPLC2 did not respond to a small dark object (8.8 deg) or a dark bar moving at 22 deg/s, while five other lobula types did.' },
  { id: 'certel-oa-male', paper: 'certel2007', where: 'Fig. 2 legend', checked: '2026-11-28',
    text: 'Males lacking octopamine court other males more.' },
  { id: 'keleman-rejection', paper: 'keleman2012', where: 'abstract', checked: '2026-11-28',
    text: 'Males learn through experience to suppress courtship towards females that have already mated.' },
]

export interface Role { plain: string; sci: string; sentence: string; claim: string | null;
  lesion: 'lesion:p1' | 'lesion:mal' | null }

// Plain labels as in the round-9 design. A sentence appears only once its claim is checked (empty otherwise).
export const ROLES: Record<GroupId, Role> = {
  f_cells_fore: { plain: 'Female-scent taste', sci: 'ppk23 F cells · forelegs', claim: 'toda-f-cells', lesion: null,
    sentence: 'They respond to the female pheromone 7,11-HD, and males need them to court females robustly (Toda et al. 2012).' },
  m_cells_fore: { plain: 'Male-scent taste', sci: 'ppk23 M cells · forelegs', claim: 'kallman-m-cells', lesion: null,
    sentence: 'They respond to male pheromones, and activating them lowers wing extension, the posture of courtship song ' +
      '(Kallman et al. 2015).' },
  gr32a_grn: { plain: 'Bitter / male-mark taste', sci: 'Gr32a · legs, mouth', claim: 'miyamoto-gr32a', lesion: null,
    sentence: 'Males without their Gr32a receptor court males and mated females, so these cells detect a pheromone that ' +
      'holds courtship back (Miyamoto and Amrein 2008).' },
  or67d_orn: { plain: 'Male-scent smell', sci: 'Or67d (cVA) · antennae', claim: 'kurtovic-or67d', lesion: null,
    sentence: 'They detect the male pheromone cVA, and males without their Or67d receptor court other males ' +
      '(Kurtovic et al. 2007).' },
  vab3: { plain: 'Go relay', sci: 'vAB3 · nerve cord', claim: 'clowney-f-vab3', lesion: null,
    sentence: 'Activated by the female-sensing foreleg cells, it excites P1 (Clowney et al. 2015).' },
  mal: { plain: 'Brake relay', sci: 'mAL · inhibits P1', claim: 'kallman-f-m-mal', lesion: 'lesion:mal',
    sentence: 'Activated by both female- and male-sensing foreleg cells, it inhibits P1 (Kallman et al. 2015).' },
  p1: { plain: 'Decision centre', sci: 'P1 / pC1', claim: 'hoopfer-p1-state', lesion: 'lesion:p1',
    sentence: 'Its activity triggers song (von Philipsborn et al. 2011), and it promotes a lasting internal state that ' +
      'favours both courtship and aggression (Hoopfer et al. 2015).' },
  song_dn: { plain: 'Song command', sci: 'pIP10, pMP2 · descending', claim: 'vp-pip10-song', lesion: null,
    sentence: 'Descending neurons that run from the brain to the nerve cord, of which pIP10 is necessary and ' +
      'sufficient to trigger song (von Philipsborn et al. 2011). In the model, their firing counts as the yes.' },
  lc10a: { plain: 'Moving-target eye cells', sci: 'LC10a · lobula', claim: 'ribeiro-lc10', lesion: null,
    sentence: 'Males rely on LC10 neurons, the class LC10a belongs to, to track a fly-size moving object during ' +
      'courtship (Ribeiro et al. 2018).' },
  lplc2: { plain: 'Looming eye cells', sci: 'LPLC2 · lobula plate', claim: 'ache-lplc2', lesion: null,
    sentence: 'Together with LC4, these cells form the main direct visual input to the giant-fibre escape neuron, ' +
      'and their input encodes the size of an approaching object (Ache et al. 2019).' },
}

// MaleCNS superclasses in plain words, from the definitions in Berg et al. 2026 (Methods, "Superclass"; claim
// berg-superclass). A superclass not listed gets no sentence.
export const SUPERCLASS: Record<string, string> = {
  ol_intrinsic: 'A neuron contained entirely within the optic lobe (the visual system).',
  cb_intrinsic: 'A neuron contained entirely within the central brain.',
  vnc_intrinsic: 'A neuron contained entirely within the nerve cord.',
  visual_projection: 'A visual projection neuron, which connects the optic lobe to the central brain.',
  visual_centrifugal: 'A visual centrifugal neuron, which connects the central brain back to the optic lobe.',
  ol_sensory: 'A sensory neuron whose axon enters the optic lobe from the periphery.',
  cb_sensory: 'A sensory neuron whose axon enters the brain from the periphery.',
  vnc_sensory: 'A sensory neuron whose axon enters the nerve cord from the periphery.',
  sensory_ascending: 'A sensory neuron that extends from the nerve cord into the brain.',
  sensory_descending: 'A sensory neuron that extends from the brain into the nerve cord.',
  ascending_neuron: 'An ascending neuron, whose cell body sits in the nerve cord and which extends into the brain.',
  descending_neuron: 'A descending neuron, whose cell body sits in the brain and which extends into the nerve cord.',
  vnc_motor: 'A motor neuron, whose axon leaves the nerve cord for a muscle.',
  cb_motor: 'A motor neuron, whose axon leaves the brain for a muscle.',
  vnc_efferent: 'A non-motor efferent neuron of the nerve cord.',
  cb_efferent: 'A non-motor efferent neuron of the central brain.',
  efferent_ascending: 'A non-motor efferent neuron running from the nerve cord into the brain.',
  efferent_descending: 'A non-motor efferent neuron running from the brain into the nerve cord.',
  cb_endocrine: 'An endocrine neuron, which connects the central brain to a hormone gland (corpora allata or cardiaca).',
}

/** Transmitters in plain words; the MaleCNS consensus is a prediction from the EM images. */
export const TRANSMITTER: Record<string, string> = {
  acetylcholine: 'acetylcholine', gaba: 'GABA', glutamate: 'glutamate', dopamine: 'dopamine',
  octopamine: 'octopamine', serotonin: 'serotonin', histamine: 'histamine', unclear: 'not predicted with confidence',
}

const RUN: SourceRef = { run: 'current' }
const FICTION: SourceRef = { fiction: true }

export const HELP: Record<PanelId, PanelHelpText> = {
  phone: {
    title: 'The phone',
    intro: 'The dating-app side of the screen is fiction. Only the cue set behind each profile comes from the study.',
    items: [
      { label: 'Profiles (Vera, Olive, Marla, Milo)', refs: [FICTION, { ledger: 'profiles.virgin_female' },
        { ledger: 'profiles.or67d_female' }, { ledger: 'profiles.mated_female' }, { ledger: 'profiles.male' }],
        plain: 'The names, bios and photos are fiction, and the photos are AI-generated illustrations. Each profile turns on one of the study\'s cue sets.' },
      { label: 'Meet', refs: [RUN, { ledger: 'courtship.tap_window_ms' }],
        plain: 'Runs one live meeting, a single tap, of the model brain with this profile\'s cues and logs it in a run manifest.' },
      { label: 'Match or pass', refs: [{ ledger: 'readout.yes_min_spikes' }, { paper: 'shiu2024' }],
        plain: 'A match is recorded when his song command neurons fire in the meeting window, and a pass when they stay silent.' },
    ],
  },
  senses: {
    title: 'What he senses',
    intro: 'Her cues reach sensory neurons on his legs and antennae, outside the brain, so they are drawn on his body. ' +
      'Her cue set comes from the study, while the profile around it is fiction. Each sensor glows as it spikes.',
    items: [
      { label: 'Female scent (F cells)', refs: [{ ledger: 'courtship.f_cell_rate_hz' }, { paper: 'toda2012' }],
        plain: 'Foreleg taste cells for female pheromone, driven at this rate above rest during the tap.' },
      { label: 'Male scent (M cells)', refs: [{ ledger: 'courtship.m_cell_rate_hz' }, { paper: 'toda2012' }],
        plain: 'Foreleg taste cells for male pheromone. No rate has been published for them, so the F-cell rate is borrowed.' },
      { label: 'Bitter / male mark (Gr32a)', refs: [{ ledger: 'courtship.gr32a_rate_sweep_hz' }, { paper: 'lacaille2007' }],
        plain: 'Gr32a taste cells, driven inside their measured range.' },
      { label: 'cVA smell (Or67d)', refs: [{ ledger: 'courtship.cva_rate_sweep_hz' }, { paper: 'kohl2013' }],
        plain: 'Antennal smell cells for the male scent cVA, driven inside the calibrated range.' },
      { label: 'Resting smell input', refs: [{ ledger: 'ambient.rest_priority' }, { paper: 'hallem2006' }],
        plain: 'Smell cells fire at their measured resting rates throughout, and cue rates are added on top.' },
      { label: 'Body drawing', refs: [FICTION], plain: 'A drawing to show where the sensors are, not anatomy data.' },
    ],
  },
  eye: {
    title: 'What he sees',
    intro: 'His two compound eyes, as the flyvis eye model renders the scene.',
    items: [
      { label: 'Eye view', refs: [{ paper: 'lappalainen2024' }, { ledger: 'vision.frame_ms' }],
        plain: 'The flyvis model of the fly\'s eye, one hexagon per eye column.' },
      { label: 'Eye to brain', refs: [{ ledger: 'vision.gain_hz' }, { paper: 'lappalainen2024' }],
        plain: 'Eye-model activity becomes firing rates on the matching MaleCNS optic cells, at a fitted gain.' },
      { label: 'Held-out vision test', refs: [{ result: 'test_vision_da' }, { result: 'test_vision' }],
        plain: 'The saved runs of the moving-dot scenes.' },
      { label: 'The TuTuA switch', refs: [{ paper: 'schretter2025' }, { ledger: 'tonic.tutua_rest_hz' },
        { ledger: 'tonic.tutua_rest_iqr_hz' }],
        plain: 'In flies, the wiring suggests that TuTuA_2 inhibits the moving-target eye cells (LC10a), and it quiets ' +
          "in courting males. When it is driven at its resting rate, the model's P1 route does not quiet it, so this " +
          'switch does not work in the model.' },
    ],
  },
  brainSettings: {
    title: 'Change his brain',
    intro: 'Each change copies a published study and re-runs the meeting.',
    items: [
      { label: 'Dopamine', refs: [{ ledger: 'dopamine.fitted_gain' }, { paper: 'zhang2018' }],
        plain: 'Scales how strongly mAL inhibits P1, since in flies dopamine makes P1 less sensitive to that inhibition. ' +
          "The value marked 'fit' is the fitted value, which reproduces a naive male's per-tap courtship rate. 'none' " +
          'runs the wiring alone with no dopamine mechanism, and the other values give the strength of the brake as a share of full.' },
      { label: 'Octopamine loss', refs: [{ paper: 'certel2007' }],
        plain: "Removes the output of octopamine neurons, copying males without octopamine, which court males as well as females." },
      { label: 'GABA (ethanol-like)', refs: [{ ledger: 'ethanol.gaba_gain_points' }, { paper: 'roberto2003' }],
        plain: "Scales every GABA synapse, copying ethanol's enlargement of evoked GABA-A currents (measured in rat, not fly)." },
      { label: 'Cut P1', refs: [{ paper: 'vonphilipsborn2011' }],
        plain: 'P1 still fires, but its outgoing synapses are removed. In flies, silencing small sets of neurons that ' +
          'include P1 sharply reduces song.' },
      { label: 'Cut mAL', refs: [{ paper: 'zhang2018' }, { paper: 'kallman2015' }],
        plain: 'mAL still fires, but its outgoing synapses are removed. In flies, silencing mAL strongly promotes ' +
          'courtship of females and makes males court other males.' },
      { label: 'Cut antennae', refs: [{ paper: 'clowney2015' }],
        plain: "Removes the antennal smell input. In flies, removing the antennae raised P1's response to mated females." },
      { label: 'Scene', refs: [{ ledger: 'vision.gain_hz' }, { paper: 'hindmarshsten2021' }],
        plain: 'Sets what he sees during the meeting, which is either nothing, a moving dot or a loom.' },
    ],
  },
  brain: {
    title: 'His brain',
    intro: 'The whole male central nervous system, one dot per neuron cell body.',
    items: [
      { label: 'Positions', refs: [{ paper: 'berg2026' }],
        plain: 'Each dot sits at its neuron\'s real cell-body position in the MaleCNS v1.0 connectome.' },
      { label: 'Glow', refs: [RUN, { paper: 'berg2026' }],
        plain: 'A neuron glows in its transmitter\'s colour when it spikes in this run, and the glow fades over a few ' +
          'frames. The colours follow the MaleCNS prediction, with a key under the title.' },
      { label: 'Wiring', refs: [{ paper: 'berg2026' }, { ledger: 'malecns_calibration.w_syn_malecns' }],
        plain: 'Every connection from the connectome, with one weight per synapse.' },
    ],
  },
  flow: {
    title: 'From sensing to acting',
    intro: 'The documented routes between the study\'s groups. Arrows excite, the T-bar inhibits and dashed lines are ' +
      'indirect. An arrow lights once its source group has fired in this run.',
    items: [
      { label: 'Female scent → go relay', refs: [{ paper: 'clowney2015' }, { paper: 'kallman2015' }],
        plain: 'F cells activate vAB3 (Kallman et al. call the matching class PPN1).' },
      { label: 'Female scent → brake relay', refs: [{ paper: 'kallman2015' }], plain: 'F cells activate mAL.' },
      { label: 'Male scent → brake relay', refs: [{ paper: 'kallman2015' }], plain: 'M cells activate mAL.' },
      { label: 'Male mark → brake relay', refs: [{ paper: 'koganezawa2010' }],
        plain: 'Gr32a terminals contact mAL in the subesophageal ganglion.' },
      { label: 'cVA smell ⇢ decision centre', refs: [{ paper: 'clowney2015' }, { paper: 'kohl2013' }],
        plain: 'An indirect route through DA1 projection neurons to excitatory and inhibitory lateral-horn neurons whose ' +
          'projections overlap P1. Smells alone, cVA included, do not excite P1.' },
      { label: 'Go relay → decision centre', refs: [{ paper: 'clowney2015' }], plain: 'vAB3 excites P1.' },
      { label: 'Brake relay ⊣ decision centre', refs: [{ paper: 'kallman2015' }], plain: 'mAL inhibits P1.' },
      { label: 'Decision centre → song command', refs: [{ paper: 'vonphilipsborn2011' }],
        plain: 'P1 activity triggers song, and the song command neuron pIP10 most likely receives P1 input (proposed, not shown).' },
    ],
  },
  verdict: {
    title: 'The verdict',
    intro: 'This run\'s answer, and the saved rate for the same fly over many meetings.',
    items: [
      { label: 'Yes or no', refs: [{ ledger: 'readout.yes_min_spikes' }, RUN],
        plain: 'Yes when the song command neurons spike at least once in the window after touch.' },
      { label: 'Saved rate', refs: [{ result: 'calibration_m2_cva_da_fa' }, { result: 'calibration_m2_cva_fa' }],
        plain: 'The share of saved meetings that said yes, with n and a 95% interval.' },
      { label: '95% interval', refs: [{ paper: 'wilson1927' }], plain: 'A Wilson score interval for that share.' },
      { label: 'Setup & details', refs: [RUN],
        plain: 'Shows how this meeting differs from the study\'s standard one, along with the spike counts, n and the result file.' },
    ],
  },
  dotError: {
    title: 'Where the model is wrong',
    intro: 'With a moving target in view the model sings less. Real flies do not, so this is an error of the model.',
    items: [
      { label: 'Blind males court', refs: [{ paper: 'ribeiro2018' }],
        plain: 'In flies, blind and sighted males start courting alike.' },
      { label: 'Aroused males chase', refs: [{ paper: 'hindmarshsten2021' }],
        plain: 'An aroused male chases a moving target.' },
      { label: 'LPLC2 ignores small dots', refs: [{ paper: 'stadele2020' }],
        plain: 'A real LPLC2 neuron does not respond to a small moving object.' },
      { label: 'The model\'s route', refs: [{ result: 'test_vision_da' }, { result: 'test_vision' }],
        plain: 'In the model the dot drives LPLC2 → PVLP069 → AVLP710m, which inhibits the song command pIP10 ' +
          '(traced for the vision test). The saved held-out rates are under Setup & details.' },
    ],
  },
  activity: {
    title: 'Activity over time',
    intro: 'Spikes per frame of each group across the whole meeting.',
    items: [{ label: 'Lines', refs: [RUN, { ledger: 'app.frame_ms' }], plain: 'One line per group, from this run.' }],
  },
  goBrake: {
    title: 'Go vs brake',
    intro: 'Spikes of the go relay (vAB3) and the brake relay (mAL) since touch. Both counts are shown, and neither is ' +
      'declared the winner.',
    items: [{ label: 'Counts', refs: [RUN, { paper: 'clowney2015' }, { paper: 'kallman2015' }],
      plain: 'Total spikes of each group since touch.' }],
  },
  raster: {
    title: 'Decision-centre cells',
    intro: 'One row per neuron, one dot per spike.',
    items: [
      { label: 'P1 rows', refs: [RUN, { paper: 'rubin2025' }], plain: 'Every P1 (pC1) neuron in the model.' },
      { label: 'Song rows', refs: [RUN, { paper: 'vonphilipsborn2011' }], plain: 'The song command neurons (pIP10, pMP2).' },
    ],
  },
  messengers: {
    title: 'Chemical messengers',
    intro: 'Every spike in the brain this frame, sorted by the transmitter the firing neuron releases.',
    items: [{ label: 'Transmitters', refs: [RUN, { paper: 'berg2026' }],
      plain: 'Each neuron\'s transmitter is the MaleCNS consensus prediction.' }],
  },
  caption: {
    title: 'What happened',
    intro: 'Written from this run\'s spikes, not scripted.',
    items: [{ label: 'Sequence', refs: [RUN], plain: 'The first spike after touch of each downstream group, in order.' }],
  },
  inspect: {
    title: 'Neuron card',
    intro: 'What MaleCNS records about the clicked neuron.',
    items: [
      { label: 'Type, kind, side, sex genes, synonyms, ID', refs: [{ paper: 'berg2026' }],
        plain: 'The MaleCNS v1.0 annotations for this neuron.' },
      { label: 'Transmitter', refs: [{ paper: 'berg2026' }], plain: 'The MaleCNS consensus prediction.' },
      { label: 'Role', refs: [{ paper: 'kallman2015' }, { paper: 'vonphilipsborn2011' }, { paper: 'hoopfer2015' },
        { paper: 'ribeiro2018' }, { paper: 'ache2019' }],
        plain: 'Given only for the study\'s own groups, with one checked sentence each. Any other neuron gets none.' },
      { label: 'This meeting', refs: [RUN], plain: 'How many times it spiked in this run.' },
      { label: 'Try it', refs: [{ result: 'h2_lesions_m2_da_cva_f1' }],
        plain: 'Saved rates with and without the documented cut, from the lesion runs.' },
    ],
  },
  mindQ1: {
    title: '1 · Can the wiring alone make the choice?',
    intro: 'Rogers and McClelland 2014 (section 3.2.4) place the knowledge in the connections, whereas Thagard 2005 ' +
      '(pp. 155-157) argues that firing is not solely a function of synaptic inputs. H4 and H0.',
    items: [
      { label: 'From bare wiring to a fly-like choice', refs: [{ result: 'score_m0' }, { result: 'score_m0a' },
        { result: 'score_m1' }, { result: 'score_m2' }, { result: 'calibration_m2_cva_fa' }, { result: 'calibration_m2_cva_da_fa' }],
        plain: 'The yes rate per partner at the high cue rate on each model. The first steps come from the original ' +
          'ladder runs, the last two from the rebuilt model.' },
      { label: 'The corrections', refs: [{ paper: 'shiu2024' }, { paper: 'yaksi2010' }, { paper: 'kallman2015' },
        { paper: 'clowney2015' }, { ledger: 'cva_fit.bypass_gain' }],
        plain: 'Signs from transmitters, antennal-lobe electrical synapses, excitatory female-pheromone cells and vAB3, ' +
          'and a cVA route gain that is fitted, not measured.' },
      { label: 'Shuffled wiring and the fly', refs: [{ result: 'calibration_shuffled_m2_cva_fa' },
        { ledger: 'readout.fallback_target_yes' }, { paper: 'zhang2018' }],
        plain: 'Song on 100 shuffled networks, and the per-tap rate of a fly lacking the DopR2 receptor.' },
    ],
  },
  mindQ2: {
    title: '2 · What does the wiring need?',
    intro: 'Dopamine lowers P1’s sensitivity to inhibition from mAL (Zhang et al. 2018). Signal detection separates ' +
      'sensitivity (d′) from bias (criterion c) (Bechtel et al. 1998). H4, H5 and H3.',
    items: [
      { label: 'Dopamine as a dial', refs: [{ result: 'h4_fit_h4_sweep_m2' }, { ledger: 'dopamine.fitted_gain' },
        { ledger: 'dopamine.fit_target_yes' }, { ledger: 'dopamine.knockdown_yes' }, { ledger: 'readout.fallback_target_yes' }],
        plain: 'The virgin-female yes rate as the gain on mAL’s inhibition of P1 goes from 1 to 0. The sweep predates ' +
          'the cVA gain, and the fitted point comes from the final calibration run.' },
      { label: 'Willingness and discrimination', refs: [{ result: 'decision_f1_wiring' }, { result: 'decision_f1_da' },
        { ledger: 'analysis.smallest_change_z' }, { paper: 'certel2007' }],
        plain: 'd′ and c between virgin female and male, with 90% bootstrap intervals. A change counts at 0.5 z or more.' },
      { label: 'Across taps (H3)', refs: [{ paper: 'keleman2012' }],
        plain: 'Not tested. The model resets between taps and its synapses never change.' },
    ],
  },
  mindQ3: {
    title: '3 · Where is the choice made?',
    intro: 'Parallel layers (Brooks 1991) against one or a few decision modules (Langley et al. 2009), with P1 ' +
      'as the candidate hub. H2.',
    items: [
      { label: 'Silencing', refs: [{ result: 'h2_lesions_m2_da_cva_f1' }, { result: 'h0_test_m2_cva_da_f1' },
        { result: 'checks_final' }, { paper: 'vonphilipsborn2011' }, { paper: 'zhang2018' }, { paper: 'kallman2015' },
        { paper: 'kurtovic2007' }, { paper: 'miyamoto2008' }],
        plain: 'The yes rate per partner with one population silenced, in the fitted dopamine state, against the direction reported in flies.' },
      { label: 'Driving P1 directly', refs: [{ result: 'p1a_m2_cva_da_fa' }, { result: 'checks_final' }, { paper: 'rubin2026' }],
        plain: 'Song when three P1 types are driven, and the published pC1 type activations.' },
    ],
  },
  mindQ4: {
    title: '4 · What does the hub weigh?',
    intro: 'Graded constraint satisfaction (Rogers and McClelland 2014, section 2.2) against satisficing (Simon 1996), ' +
      'where a tie reads as can’t tell (Markman 1999, pp. 18-19). H1.',
    items: [
      { label: 'Cue mixtures', refs: [{ result: 'h1_combos_m2_cva_da_fa' }],
        plain: 'Every combination of the four cue groups, 200 taps each, in the fitted dopamine state.' },
      { label: 'Held-out fit', refs: [{ result: 'checks_final' }],
        plain: 'Both rules fitted on 10 mixtures and judged on the 5 others by log-likelihood per tap.' },
    ],
  },
  mindQ5: {
    title: '5 · Does it choose like a fly?',
    intro: 'Three fly results were set aside as a test before any change to the model. The final model was rebuilt after ' +
      'the test set had been opened, so partner results are post hoc. H0.',
    items: [
      { label: 'Partners', refs: [{ result: 'calibration_m2_cva_da_fa' }, { result: 'checks_final' }, { paper: 'kurtovic2007' },
        { paper: 'zhang2018' }],
        plain: 'Virgin female against male, mated female and cVA-scented female, scored in the dopamine state.' },
      { label: 'Held-out tests', refs: [{ result: 'h0_test_m2_cva_da_f1' }, { paper: 'kurtovic2007' }, { paper: 'miyamoto2008' }],
        plain: 'Or67d or Gr32a removed. In flies each removal raises courtship.' },
      { label: 'Visual cue (extension)', refs: [{ result: 'vision_test' }, { paper: 'stadele2020' }, { paper: 'ribeiro2018' }],
        plain: 'A moving dot lowers song through LPLC2, which in real flies does not respond to such a dot.' },
    ],
  },
}
