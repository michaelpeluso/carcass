// The glossary (2026-11-29: "more terms in the glossary" with a search box; DEC-051). One list shared by the nav's
// Glossary panel and the words marked on every page (DEC-055), which matchTerms finds. Plain wording first; a term
// about the fly links its paper (checked against ledger/literature.yaml's summary of that paper).
import type { SourceRef } from './sources'

export const GROUPS = ['The fly', 'Brain and chemistry', 'Computing', 'Cognitive science', 'How the study works'] as const
export type GroupName = typeof GROUPS[number]

/** A term; `match` lists the words that mark it in page text, replacing the forms taken from its name. */
/** `not` lists phrases in which a match is an everyday word, not the term ("50 Hz sensitivity"). */
export interface Term { id: string; term: string; group: GroupName; text: string; match?: string[]; not?: string[]; ref?: SourceRef }

export const TERMS: Term[] = [
  // The fly
  { id: 'drosophila', term: 'Fruit fly (Drosophila)', group: 'The fly', text: 'Drosophila melanogaster, the small fly found around ripe fruit. Its genes and brain are among the best studied of any animal.', ref: { paper: 'rings2019' } },
  { id: 'courtship', term: 'Courtship', group: 'The fly', text: 'The male’s ritual for winning a mate, in which he follows her, taps her with a foreleg, sings by vibrating one wing, licks and tries to mate.', ref: { paper: 'rings2019' } },
  { id: 'tap', term: 'Tap', group: 'The fly', text: 'The male touches the other fly with a foreleg, where taste cells read its pheromones. Each tap prompts a fresh decision to court or not.', ref: { paper: 'zhang2018' } },
  { id: 'song', term: 'Courtship song', group: 'The fly', text: 'A buzz the male makes by vibrating one wing. In this study a “yes” means the song neurons fired during the tap.', ref: { paper: 'vonphilipsborn2011' } },
  { id: 'virgin', term: 'Virgin female', group: 'The fly', text: 'A female that has not mated. Males court virgin females most.' },
  { id: 'mated', term: 'Mated female', group: 'The fly', text: 'A female that has mated. She carries male scents passed on during mating, which make her less attractive to other males.', ref: { paper: 'rings2019' } },
  { id: 'eclosion', term: 'Eclosion', group: 'The fly', text: 'When an adult fly climbs out of its pupal case. A “just eclosed” female is a young virgin.' },
  { id: 'foreleg', term: 'Foreleg', group: 'The fly', text: 'One of the two front legs. A male’s forelegs carry taste cells that read pheromones on contact.', ref: { paper: 'toda2012' } },
  { id: 'antenna', term: 'Antenna', group: 'The fly', text: 'The fly’s nose, which carries smell neurons that detect odours, including the male scent cVA.', ref: { paper: 'kurtovic2007' } },
  { id: 'pheromone', term: 'Pheromone', group: 'The fly', text: 'A chemical signal flies smell or taste on each other. It tells a male the other fly’s sex and whether she has mated.', ref: { paper: 'rings2019' } },
  { id: '711hd', term: '7,11-HD', group: 'The fly', text: 'The female pheromone (7,11-heptacosadiene), a waxy chemical on her body. It excites taste cells on the male’s forelegs and arouses him.', ref: { paper: 'toda2012' } },
  { id: '7t', term: '7-T', group: 'The fly', text: 'A male pheromone (7-tricosene) tasted on contact. It discourages males from courting other males.', ref: { paper: 'rings2019' } },
  { id: 'cva', term: 'cVA', group: 'The fly', text: 'A male scent (11-cis-vaccenyl acetate), smelled through Or67d neurons. Males pass it to females when they mate.', ref: { paper: 'kurtovic2007' } },
  { id: 'fruitless', term: 'fruitless and doublesex', group: 'The fly', text: 'Two genes that build the male-specific parts of the nervous system, including the courtship circuits.', ref: { paper: 'rings2019' } },

  // Brain and chemistry
  { id: 'neuron', term: 'Neuron', group: 'Brain and chemistry', text: 'A nerve cell. Each dot in the app’s brain is one neuron’s cell body.' },
  { id: 'spike', term: 'Spike', group: 'Brain and chemistry', text: 'A brief electrical pulse, which is how a neuron signals to the next one.' },
  { id: 'synapse', term: 'Synapse', group: 'Brain and chemistry', text: 'A contact where one neuron passes a signal to another. A connectome counts the synapses between every pair of neurons.' },
  { id: 'cns', term: 'Central nervous system (CNS)', group: 'Brain and chemistry', text: 'The brain plus the nerve cord. MaleCNS maps all of it for one male fly.', ref: { paper: 'berg2026' } },
  { id: 'nervecord', term: 'Nerve cord', group: 'Brain and chemistry', match: ['nerve cord', 'VNC'], text: 'The fly’s equivalent of a spinal cord, running from the head down through the body. It drives the legs and wings.' },
  { id: 'sensory', term: 'Sensory neuron', group: 'Brain and chemistry', text: 'A neuron that detects something outside, such as a taste or smell. The model is driven only through these.' },
  { id: 'descending', term: 'Descending neuron', group: 'Brain and chemistry', text: 'A neuron that carries a command from the brain down to the nerve cord, for example to start the song.' },
  { id: 'excite', term: 'Excite / inhibit', group: 'Brain and chemistry', match: ['excite', 'excites', 'excitatory', 'excitation', 'inhibit', 'inhibits', 'inhibitory', 'inhibition'], text: 'An exciting synapse makes the next neuron more likely to spike, while an inhibiting one makes it less likely. This is the synapse’s “sign”.' },
  { id: 'transmitter', term: 'Neurotransmitter', group: 'Brain and chemistry', text: 'The chemical a neuron releases at its synapses. The model gives each synapse its sign from the transmitter, so acetylcholine excites while GABA, glutamate and histamine inhibit.' },
  { id: 'ach', term: 'Acetylcholine', group: 'Brain and chemistry', text: 'A transmitter the model treats as exciting, following the sign rule of Shiu et al.', ref: { paper: 'shiu2024' } },
  { id: 'gaba', term: 'GABA', group: 'Brain and chemistry', text: 'A transmitter that inhibits. The ethanol-like setting scales its strength.', ref: { ledger: 'ethanol.gaba_gain_points' } },
  { id: 'glutamate', term: 'Glutamate', group: 'Brain and chemistry', text: 'A transmitter the model treats as inhibiting, except where a study showed the cells excite (the female-scent leg cells and the go relay).' },
  { id: 'neuromodulator', term: 'Neuromodulator', group: 'Brain and chemistry', text: 'A chemical that changes how strongly neurons respond rather than carrying a fast message itself. Dopamine and octopamine are two.' },
  { id: 'dopamine', term: 'Dopamine', group: 'Brain and chemistry', text: 'A neuromodulator. In male flies it makes the decision centre (P1) less sensitive to the brake, so more taps lead to courtship.', ref: { paper: 'zhang2018' } },
  { id: 'octopamine', term: 'Octopamine', group: 'Brain and chemistry', text: 'An insect neuromodulator. Males without it still court females but also court other males.', ref: { paper: 'certel2007' } },
  { id: 'electrical', term: 'Electrical synapse', group: 'Brain and chemistry', text: 'A direct link that lets current pass between two neurons. Connectomes do not record them, so the model adds the ones a study found in the smell centre.' },
  { id: 'fcells', term: 'Female-scent taste cells (ppk23 F cells)', group: 'Brain and chemistry', text: 'Taste neurons on the male’s forelegs that fire when he touches the female pheromone.', ref: { paper: 'toda2012' } },
  { id: 'mcells', term: 'Male-scent taste cells (ppk23 M cells)', group: 'Brain and chemistry', text: 'Taste neurons on the male’s forelegs that respond to male pheromones.', ref: { paper: 'toda2012' } },
  { id: 'gr32a', term: 'Bitter / male-mark taste (Gr32a)', group: 'Brain and chemistry', text: 'Taste neurons that detect a male pheromone. Males without them court other males and mated females more.', ref: { paper: 'miyamoto2008' } },
  { id: 'or67d', term: 'Male-scent smell (Or67d)', group: 'Brain and chemistry', text: 'The one class of smell neurons that detects cVA. Males without it court other males about three times more.', ref: { paper: 'kurtovic2007' } },
  { id: 'vab3', term: 'Go relay (vAB3)', group: 'Brain and chemistry', text: 'Neurons that carry the female-scent signal from the legs and excite the decision centre.', ref: { paper: 'clowney2015' } },
  { id: 'mal', term: 'Brake relay (mAL)', group: 'Brain and chemistry', text: 'Neurons driven by both female and male scents that inhibit the decision centre.', ref: { paper: 'kallman2015' } },
  { id: 'p1', term: 'Decision centre (P1)', group: 'Brain and chemistry', text: 'A cluster of male-only neurons whose activity starts courtship song. Each tap pits the go relay against the brake relay on P1.', ref: { paper: 'vonphilipsborn2011' } },
  { id: 'songdn', term: 'Song command (pIP10, pMP2)', group: 'Brain and chemistry', text: 'Descending neurons that start the song. The study reads its yes or no from them.', ref: { paper: 'vonphilipsborn2011' } },
  { id: 'lplc2', term: 'LPLC2', group: 'Brain and chemistry', text: 'Visual neurons that respond to something looming toward the fly. In the model a small moving dot reaches them, although real LPLC2 neurons do not respond to it, which makes this a model error.', ref: { paper: 'klapoetke2017' } },
  { id: 'pc1', term: 'pC1', group: 'Brain and chemistry', text: 'A cluster of brain neurons named for where it sits, all carrying the sex gene doublesex. The male’s P1 neurons are part of it, and most of its other types also start song when switched on.' },
  { id: 'orn', term: 'Smell neuron (ORN)', group: 'Brain and chemistry', match: ['ORN', 'ORNs', 'olfactory receptor neuron', 'smell neuron'], text: 'A sensory neuron on the antenna that carries one kind of odour receptor and sends its signal to one glomerulus. ORN stands for olfactory receptor neuron.', ref: { paper: 'hallem2006' } },
  { id: 'glomerulus', term: 'Glomerulus', group: 'Brain and chemistry', match: ['glomerulus', 'glomeruli'], text: 'A small knot of nerve fibres in the brain’s smell centre where all smell neurons with the same receptor meet the projection neurons that carry their signal on. DA1, for example, receives the male scent cVA.' },
  { id: 'pn', term: 'Projection neuron (PN)', group: 'Brain and chemistry', match: ['projection neuron', 'PN', 'PNs'], text: 'A neuron that carries smell signals from one glomerulus on to higher brain areas such as the lateral horn and the mushroom body.' },
  { id: 'mushroombody', term: 'Mushroom body', group: 'Brain and chemistry', text: 'A paired brain region where flies learn to link smells with good or bad outcomes.' },

  // Computing
  { id: 'connectome', term: 'Connectome', group: 'Computing', text: 'A complete wiring diagram of every neuron and connection. This study uses MaleCNS v1.0, with 166,700 neurons.', ref: { paper: 'berg2026' } },
  { id: 'neuralnet', term: 'Neural network', group: 'Computing', match: ['artificial neural network', 'neural networks', 'neural network'], text: 'A computing model built from many simple units joined by weighted connections, an idea borrowed from neurons and synapses. In this study the units are the fly’s own neurons.', ref: { paper: 'rogers2014' } },
  { id: 'ml', term: 'Machine learning', group: 'Computing', match: ['machine learning'], text: 'Setting a model’s weights by training it on many labelled examples, adjusting them step by step so its errors shrink. This study’s model is not trained this way.', ref: { paper: 'lecun2015' } },
  { id: 'em', term: 'Electron microscopy', group: 'Computing', text: 'How a connectome is made: the nervous system is cut into extremely thin slices, imaged at very high magnification, and every neuron is traced through the stack.' },
  { id: 'model', term: 'Model', group: 'Computing', text: 'A simplified copy of something real that can be run and tested. Claims here are about the model, not the fly.' },
  { id: 'simulation', term: 'Simulation', group: 'Computing', text: 'Running the model forward in time, step by step, to see what it does.' },
  { id: 'lif', term: 'Leaky integrate-and-fire', group: 'Computing', text: 'A simple neuron model: incoming spikes add charge, the charge slowly leaks away, and when it crosses a threshold the neuron spikes and resets.', ref: { paper: 'shiu2024' } },
  { id: 'weight', term: 'Synaptic weight', group: 'Computing', text: 'How strongly one neuron pushes another. In this model it is the number of synapses times the sign times one shared scale.', ref: { paper: 'shiu2024' } },
  { id: 'poisson', term: 'Poisson spikes', group: 'Computing', text: 'Spikes at random times with a set average rate. The senses are driven this way, so every run differs a little.' },
  { id: 'brian2', term: 'Brian2', group: 'Computing', text: 'Free simulation software for spiking neurons, written in Python. The reference engine here uses it.', ref: { paper: 'shiu2024' } },
  { id: 'gpu', term: 'GPU', group: 'Computing', text: 'A graphics card, which does thousands of small calculations at once. The project’s own engine runs many meetings on it in parallel and gives the same spikes as Brian2.' },
  { id: 'seed', term: 'Seed', group: 'Computing', text: 'Which random draw of background noise a run uses. The same seed always gives the same run.' },
  { id: 'ledger', term: 'Ledger', group: 'Computing', text: 'The project’s list of every number the model uses, each with its source or marked as fitted.' },
  { id: 'malecns', term: 'MaleCNS', group: 'Computing', text: 'The complete wiring map of one male fruit fly’s central nervous system, brain and nerve cord together: 166,700 neurons. The model is built from version 1.0.', ref: { paper: 'berg2026' } },
  { id: 'flywire', term: 'FlyWire', group: 'Computing', text: 'A wiring map of one adult female fruit fly’s brain, without the nerve cord: more than 125,000 neurons and 50 million connections. In 2024 it became a whole-brain simulation.', ref: { paper: 'shiu2024' } },
  { id: 'threshold', term: 'Spike threshold', group: 'Computing', match: ['threshold'], not: ['activity threshold', 'threshold for every', 'threshold P1'], text: 'The level of charge at which a model neuron fires a spike, after which its charge resets.', ref: { paper: 'shiu2024' } },
  { id: 'refractory', term: 'Refractory period', group: 'Computing', match: ['refractory period', 'refractory'], text: 'A short pause after each spike during which a neuron cannot fire again and ignores its input.' },

  // Cognitive science
  { id: 'cogsci', term: 'Cognitive science', group: 'Cognitive science', text: 'The study of how minds work, drawing on psychology, neuroscience, computer science, philosophy and linguistics.' },
  { id: 'marr', term: 'Marr’s three levels', group: 'Cognitive science', text: 'Three ways to explain a mind (Marr 1982), namely what problem it solves (computational), by what steps (algorithm), and in what hardware (implementation).' },
  { id: 'algorithm', term: 'Algorithm', group: 'Cognitive science', text: 'The steps that turn an input into an output. This study’s claims are about the algorithm behind the courtship choice.' },
  { id: 'representation', term: 'Representation', group: 'Cognitive science', text: 'How information is held inside a mind or machine, for example as a summed score or as a set of rules.' },
  { id: 'internalstate', term: 'Internal state', group: 'Cognitive science', text: 'A condition inside the animal, such as motivation or arousal, that changes how it responds to the same input.' },
  { id: 'module', term: 'Module (hub)', group: 'Cognitive science', text: 'One central part that makes a decision for the whole system. One account of the courtship choice (Langley et al. 2009).' },
  { id: 'layers', term: 'Parallel layers', group: 'Cognitive science', text: 'Several routes that each link senses to action without a central decider (Brooks 1991). The rival account to a hub.' },
  { id: 'veto', term: 'Add up vs veto', group: 'Cognitive science', match: ['veto'], text: 'Two ways cues could combine: summed into one score (adding), or one cue blocking the choice outright (a veto, as when every cue must pass in the satisficing of Simon 1996).' },
  { id: 'sdt', term: 'Signal detection theory', group: 'Cognitive science', text: 'A way to split a yes/no choice into two parts, which are how well the chooser tells two things apart and how willing it is to say yes.' },
  { id: 'criterion', term: 'Criterion (c)', group: 'Cognitive science', text: 'In signal detection, how readily the chooser says yes, whatever the input.' },
  { id: 'dprime', term: 'Sensitivity (d′)', group: 'Cognitive science', not: ['Hz sensitivity', 'sensitivity run', 'inhibition sensitivity'], text: 'In signal detection, how well the chooser tells the two inputs apart (here, a virgin female from a male).' },
  { id: 'hypothesis', term: 'Hypothesis', group: 'Cognitive science', match: ['hypothesis', 'hypotheses'], text: 'A claim set up to be tested. The study has six (H0 to H5), each a contest between two accounts.' },

  // How the study works
  { id: 'lesion', term: 'Cut (lesion)', group: 'How the study works', text: 'Removing a group’s outgoing connections, so it still fires but nothing downstream hears it. It is used to see which parts the decision needs.' },
  { id: 'condition', term: 'Condition', group: 'How the study works', text: 'One named setting of the model, such as wiring alone, dopamine added, or P1 cut. Every run records its condition.' },
  { id: 'yesrate', term: 'Yes rate', group: 'How the study works', text: 'The share of taps that end in song, out of about 200 runs of the same condition.' },
  { id: 'ci', term: 'Confidence interval', group: 'How the study works', text: 'The range a measured rate would plausibly fall in if the runs were repeated.' },
  { id: 'calibration', term: 'Calibration set', group: 'How the study works', match: ['calibration set'], text: 'Fly results the model was allowed to be tuned on.' },
  { id: 'heldout', term: 'Held-out test', group: 'How the study works', match: ['held-out test', 'held-out', 'held out'], text: 'Fly results kept aside before any tuning and used only to test the model afterwards. Only these count as validation.' },
  { id: 'fitted', term: 'Fitted vs measured', group: 'How the study works', match: ['fitted value', 'fitted'], text: 'A measured number comes from an experiment, whereas a fitted one was chosen to make the model match a fly result. The dopamine strength is the main fitted number.' },
  // The Parameters page's other value types (2026-12-04); "published" is an everyday word, so it marks no text.
  { id: 'published', term: 'Published value', group: 'How the study works', match: [], text: 'A number taken from a published study and cited beside it. It may be a measurement from experiments or a value an earlier model used.' },
  { id: 'sweep', term: 'Parameter sweep', group: 'How the study works', match: ['parameter sweep', 'swept'], text: 'Running the model over a stated range of values for one number instead of fixing it, to show how the results depend on that number.' },
  { id: 'display', term: 'Display setting', group: 'How the study works', match: ['display setting'], text: 'A number that changes how the app runs or shows the model, such as the length of a replay frame. It does not change the model itself.' },
  { id: 'openproblem', term: 'Open problem', group: 'How the study works', match: ['open problem'], text: 'A known way the model departs from the fly, or a check it has not passed, that is not yet fixed. Each one says what it means for the results.' },
  { id: 'scaffold', term: 'Scaffold', group: 'How the study works', text: 'A choice the model had to make that the data do not settle, written down with its reason and how to replace it.' },
  { id: 'wiringalone', term: 'Wiring alone', group: 'How the study works', text: 'The model with only the connectome’s connections and no added mechanisms.' },
  { id: 'alcohol', term: 'Alcohol-like condition', group: 'How the study works', match: ['alcohol-like condition', 'alcohol', 'ethanol'], text: 'Males exposed to alcohol again and again court other males more readily. The model’s copy of this scales the strength of GABA.', ref: { paper: 'lee2008' } },
]

export const findTerm = (id: string): Term | undefined => TERMS.find((t) => t.id === id)

/** Terms whose name or text contains the query (case ignored); all terms for an empty query. */
export function filterTerms(q: string): Term[] {
  const s = q.trim().toLowerCase()
  return s ? TERMS.filter((t) => t.term.toLowerCase().includes(s) || t.text.toLowerCase().includes(s)) : TERMS
}

const WORD = 'A-Za-z0-9_-'   // a hyphen joins a code (RES-P1-LESION) into one word
const escape = (a: string) => a.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
/** An alias with a digit, or a capital after its first letter (P1, GABA, MaleCNS), keeps its case; others don't. */
const keepsCase = (a: string) => /\d/.test(a) || /[A-Z]/.test(a.slice(1))

/** The words that mark a term in page text: its `match` list, or else its name and the parts in its parentheses,
 * split at " / ", " and ", " vs " and ", ". One-letter symbols (c) are never matched; they are marked by hand. */
export function aliasesOf(t: Term): string[] {
  if (t.match) return t.match
  const out = new Set<string>()
  t.term.replace(/\s*\(.*?\)/g, '').split(/ \/ | and | vs /).forEach((a) => out.add(a.trim()))
  for (const p of t.term.match(/\((.*?)\)/g) ?? []) p.slice(1, -1).split(/, | \/ /).forEach((a) => out.add(a.trim()))
  return [...out].filter((a) => a.length > 1)
}

export interface TermMatch { start: number; end: number; id: string }

function compile() {
  const exact = new Map<string, string>(), loose = new Map<string, string>()
  for (const t of TERMS) for (const a of aliasesOf(t)) {
    if (keepsCase(a)) { if (!exact.has(a)) exact.set(a, t.id) } else if (!loose.has(a.toLowerCase())) loose.set(a.toLowerCase(), t.id)
  }
  const alt = (keys: string[], plural: boolean) => keys.sort((x, y) => y.length - x.length)
    .map((a) => escape(a) + (plural && a.length >= 3 ? 's?' : '')).join('|')
  // a dot inside a name (ledger key courtship.tap_window_ms) joins it too; a full stop after a word does not
  const re = (body: string, flags: string) =>
    new RegExp(`(?<![${WORD}])(?<![A-Za-z0-9_]\\.)(?:${body})(?![${WORD}])(?!\\.[A-Za-z0-9_])`, flags)
  const not = TERMS.filter((t) => t.not).map((t) => [t.id, t.not!.map((p) => p.toLowerCase())] as const)
  return { not, exact, loose, exactRe: re(alt([...exact.keys()], false), 'g'), looseRe: re(alt([...loose.keys()], true), 'gi') }
}
let compiled: ReturnType<typeof compile> | null = null

/** Every glossary word in a text: sorted by start, never overlapping, the longest kept where two start together. */
export function matchTerms(text: string): TermMatch[] {
  const c = (compiled ??= compile())
  const found: TermMatch[] = []
  for (const m of text.matchAll(c.exactRe)) found.push({ start: m.index, end: m.index + m[0].length, id: c.exact.get(m[0])! })
  for (const m of text.matchAll(c.looseRe)) {
    const k = m[0].toLowerCase()
    const id = c.loose.get(k) ?? c.loose.get(k.slice(0, -1))
    if (id) found.push({ start: m.index, end: m.index + m[0].length, id })
  }
  const low = text.toLowerCase()
  for (const [id, phrases] of c.not) for (const ph of phrases) {   // drop a term's matches inside its `not` phrases
    for (let i = low.indexOf(ph); i >= 0; i = low.indexOf(ph, i + 1)) {
      for (let k = found.length - 1; k >= 0; k--) if (found[k].id === id && found[k].start >= i && found[k].end <= i + ph.length) found.splice(k, 1)
    }
  }
  found.sort((x, y) => x.start - y.start || y.end - x.end)
  const out: TermMatch[] = []
  for (const m of found) if (!out.length || m.start >= out[out.length - 1].end) out.push(m)
  return out
}
