// The landing page: a full explanation of the project for a newcomer (2026-11-29: "explaining it to someone who
// isn't versed in cognitive science, computer science, or flies"; plans/2026-11-29-home-explainer-design.md). Eleven
// sections with a contents rail (the Mind page's layout). Glossary terms are marked with <T>. The only result numbers
// are the six in "What it found", read from GET /api/mind like the Mind page (DLV-APP-01); the rest is copy, each
// claim checked against the paper it cites (ledger/literature.yaml) or the project record.
import { useEffect, useState, type ReactNode } from 'react'
import * as api from '../api'
import { BYLINE, Rail, Sec, useActiveSection } from '../components/Page'
import { Glossed, NoGloss, T } from '../components/Term'
import { Cite } from '../components/Cite'
import { useTheme } from '../theme'
import { useApp } from '../store'
import type { MindPayload } from '../types'
import { pct } from '../components/mind/figkit'
import { RETRY_MS } from './Mind'

export const PAGE_CARDS: { href: string | null; title: string; text: string }[] = [
  { href: '#/dashboard', title: 'Dashboard', text: 'Select a partner and observe a live encounter propagate through his brain.' },
  { href: '#/findings', title: 'Findings', text: 'The six hypotheses the study tests, and the model’s results for each.' },
  { href: '#/circuit', title: 'Circuit', text: 'The cell groups between his senses and his song, and their connections.' },
  { href: '#/limitations', title: 'Limitations', text: 'The model’s assumptions, known problems and fitted parameters.' },
  { href: '#/parameters', title: 'Parameters', text: 'Every model parameter, grouped, with its source.' },
  { href: '#/references', title: 'References', text: 'Every paper, model parameter and saved result behind the application.' },
  { href: null, title: 'Fly builder', text: 'Coming next.' },
]

export const SECTIONS: [string, string][] = [
  ['question', 'Research question'],
  ['fly', 'The fruit fly and its courtship'],
  ['chemistry', 'Neurochemistry of the decision'],
  ['history', 'Historical background'],
  ['simulation', 'Connectomes, neural networks and machine learning'],
  ['made', 'Implementation'],
  ['cogsci', 'Cognitive science framing'],
  ['tested', 'Evaluation'],
  ['found', 'Results'],
  ['limits', 'Limitations'],
  ['explore', 'Application pages'],
]

/** A section's papers and course readings, each [n] linking its Sources entry. */
function Refs({ papers }: { papers: string[] }) {
  return <p className="refs">References {papers.map((k, i) => <span key={k}>{i ? ', ' : ''}<Cite paper={k} /></span>)}</p>
}

export interface Headline {
  wiringF: number | null; wiringM: number | null; daF: number | null; daM: number | null; fly: number | null
  p1F: [number | null, number | null]; p1M: [number | null, number | null]; malF: number | null
  heldPass: number | null; heldN: number | null
}

/** The six headline numbers, read from the Mind page's payload (no number on Home is typed by hand). */
export function headline(d: MindPayload): Headline {
  const h0 = (state: string, profile: string) =>
    d.h0.cells.find((c) => c.state === state && c.profile === profile && c.point === 1 && c.condition === 'baseline')?.yes ?? null
  const h2 = (condition: string, profile: string) =>
    d.h2.cells.find((c) => c.file.startsWith('h2_lesions') && c.condition === condition && c.profile === profile && c.point === 1)?.yes ?? null
  return {
    wiringF: h0('wiring', 'virgin_female'), wiringM: h0('wiring', 'male'),
    daF: h0('dopamine', 'virgin_female'), daM: h0('dopamine', 'male'), fly: d.h4.fly?.target ?? null,
    p1F: [h2('baseline', 'virgin_female'), h2('lesion:p1', 'virgin_female')],
    p1M: [h2('baseline', 'male'), h2('lesion:p1', 'male')],
    malF: h2('lesion:mal', 'virgin_female'),
    heldPass: d.tally?.h0.held_out_pass ?? null, heldN: d.tally?.h0.held_out_n ?? null,
  }
}

const P = (v: number | null) => (v == null ? 'n/a' : pct(v))

function Found({ d, failed }: { d: MindPayload | null; failed: boolean }) {
  if (!d) return <p className="muted small">{failed ? 'Saved results are unavailable until the app server is started.' : 'Loading the saved results…'}</p>
  const h = headline(d)
  const rows: [string, ReactNode, ReactNode][] = [
    ['Wiring alone', <><b>{P(h.wiringF)}</b> to a virgin female, <b>{P(h.wiringM)}</b> to a male</>,
      'The unmodified connectome rarely produces song and does not favour females over males, indicating that it cannot discriminate between them.'],
    ['Plus dopamine', <><b>{P(h.daF)}</b> to a virgin female, <b>{P(h.daM)}</b> to a male (real flies: {P(h.fly)})</>,
      'Adding one documented mechanism, dopamine reducing the brake on the decision centre, produces fly-like discrimination. Its strength was fitted to the rate observed in real flies.'],
    ['Decision centre silenced', <>to a virgin female <b>{P(h.p1F[0])} → {P(h.p1F[1])}</b>, to a male {P(h.p1M[0])} → {P(h.p1M[1])}</>,
      'Silencing P1 abolishes song toward females, identifying it as the decision centre for female cues. The small amount of song toward a male persists, suggesting a route to song that bypasses P1, although this route has not yet been traced.'],
    ['Brake relay silenced', <>to a virgin female {P(h.p1F[0])} → <b>{P(h.malF)}</b></>,
      'Removing the brake substantially increases courtship toward females.'],
    ['Held-out tests', <><b>{h.heldPass ?? 'n/a'} of {h.heldN ?? 'n/a'}</b> passed</>,
      'All three reserved fly results fail, as the model does not reproduce the increase in male-male courtship that follows loss of the male-scent senses in real flies.'],
  ]
  return (
    <>
      <p>A “yes rate” is the proportion of approximately 200 simulated encounters in which the male sang. All values below
        are read directly from the saved results, and the <a href="#/findings">Findings</a> page presents each with its
        uncertainty.</p>
      <div className="found">
        {rows.map(([k, num, text]) => <div key={k} className="found-row"><div className="fk">{k}</div><div><div className="fn">{num}</div>
          <p>{text}</p></div></div>)}
      </div>
      <p>Two further questions remain unresolved. The additive and veto rules fit the held-out mixtures equally well, and
        neither dopamine nor octopamine shifted willingness or discrimination beyond the pre-set minimum effect size. The
        question of memory across taps was not tested, as the model’s connections are fixed.</p>
    </>
  )
}

/** The opening (DEC-051; 2026-11-29: "mainly for gaining interest, like how an abstract gains interest"): title,
 * an abstract-style summary whose numbers come from the payload, a small facts list, and Figure 1, one recorded
 * meeting drawn by scripts/app/make_home_figure.py (results/app/home_figure.json names the run). */
export function Hero({ d }: { d: MindPayload | null }) {
  const theme = useTheme((s) => s.id)
  const h = d ? headline(d) : null
  const n = (v: number | null | undefined) => <span className="num">{h ? P(v ?? null) : '…'}</span>
  return (
    <header className="hero">
      <div>
        <div className="kicker">Overview</div>
        <h1 className="page-title">A whole–nervous-system simulation of a courtship decision in the male fruit fly</h1>
        <div className="byline">{BYLINE}</div>
        <div className="abstract"><span className="lbl">Summary</span><div className="lede">
          <p>When a male fruit fly makes contact with another fly, he determines within a fraction of a second whether
            to initiate courtship. With a complete map of his nervous system now available, this project asks whether that
            wiring, run as a simulation, is sufficient to reproduce his decision.</p>
          <p>Driven by its wiring alone, the model courts a virgin female in only {n(h?.wiringF)} of encounters, no more
            often than a male, indicating that the connectome by itself cannot discriminate between the two. Introducing a
            single documented mechanism, dopamine reducing the inhibition on the decision cells, raises this rate
            to {n(h?.daF)} (its strength fitted to the {n(h?.fly)} observed in real flies) and produces a preference for
            females. Targeted silencing of the circuit then demonstrates a single decision centre for females, alongside an
            untraced route for male cues that bypasses it.</p>
        </div></div>
        <dl className="facts">
          <dt>Connectome</dt><dd>MaleCNS v1.0, complete male CNS, 166,700 neurons</dd>
          <dt>Model</dt><dd>Leaky integrate-and-fire, with only sensory neurons driven</dd>
          <dt>Readout</dt><dd>Song command neurons during a 500 ms tap</dd>
          <dt>Design</dt><dd>Held-out fly results, with about 200 runs per condition</dd>
        </dl>
      </div>
      <figure>
        <img src={`/home/meeting-${theme}.png`} alt="The male fly's central nervous system, every cell body in grey, with the neurons that fired in one simulated meeting highlighted" />
        <figcaption><b>Fig. 1</b> One meeting displaying neurons that fired<br />
          <span className="sw fired" />fired <span className="sw mal" />brake <span className="sw p1" />P1{' '}
          <span className="sw song" />song <span className="sw vab3" />go relay</figcaption>
      </figure>
    </header>
  )
}

/** Home's figures in page order (group D, 2026-12-08): Fig. 1 is the hero's; the rest sit in their sections.
 * All are PNGs in one Home style, drawn per page style by scripts/app/make_stage_images.py and
 * scripts/app/make_home_figures.py (results/app/home_figures.json names the encounter's run). */
export const HOME_FIGS: { name: string; section: string; n: number }[] = [
  { name: 'meeting', section: 'hero', n: 1 }, { name: 'encounter', section: 'fly', n: 2 },
  { name: 'stages', section: 'chemistry', n: 3 }, { name: 'neuron', section: 'simulation', n: 4 },
  { name: 'levels', section: 'cogsci', n: 5 }, { name: 'results', section: 'found', n: 6 },
]

function HomeFig({ name, alt, children }: { name: string; alt: string; children: ReactNode }) {
  const theme = useTheme((s) => s.id)
  const n = HOME_FIGS.find((f) => f.name === name)!.n
  return (
    <figure className="home-fig">
      <img src={`/home/${name}-${theme}.png`} alt={alt} />
      <figcaption><b>Fig. {n}</b> {children}</figcaption>
    </figure>
  )
}

/** A ledger value as the page prints it (minus sign, unit), or null until the ledger has loaded. */
function useLedgerText(name: string, unit: string): string | null {
  const row = useApp((s) => s.ledger.find((r) => r.name === name))
  return typeof row?.value === 'number' ? `${String(row.value).replace('-', '−')} ${unit}` : null
}

function NeuronCaption() {
  const rest = useLedgerText('lif.v_rest', 'mV')
  const threshold = useLedgerText('lif.v_threshold', 'mV')
  const leak = useLedgerText('lif.tau_membrane', 'ms')
  const values = rest && threshold && leak ? ` (rest ${rest}, threshold ${threshold}, a ${leak} leak)` : ''
  return <>One model neuron. Each input adds charge, the charge leaks away, and the neuron fires when it crosses
    threshold. Its settings are the model’s{values}; the inputs are drawn for illustration.</>
}

export default function Home() {
  const [d, setD] = useState<MindPayload | null>(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {                       // retries until the server is up, like the Mind page
    let done = false
    const load = () => { if (!done) api.getMind().then((x) => { done = true; setD(x); setFailed(false) }).catch(() => setFailed(true)) }
    load()
    const t = setInterval(load, RETRY_MS)
    return () => { done = true; clearInterval(t) }
  }, [])
  const active = useActiveSection('.sec') || 'question'
  return (
    <div className="page home-long">
      <Rail label="Contents" active={active} items={SECTIONS.map(([id, title], i) => ({ id, k: String(i + 1), title }))} />
      <main><Glossed>
        <Hero d={d} />
        <p className="home-note">This page introduces the project from first principles and assumes no background in
          biology, neuroscience or computing. Underlined terms display a definition on hover, and the Glossary in the
          top bar lists every term.</p>

        <Sec id="question" n="1" title="Research question">
          <p>Every animal converts sensory input into behaviour, and between the two lies a decision. This project
            examines one well-defined instance of that process. When a male fruit fly contacts another fly, he tastes and
            smells chemical signals, pheromones, that indicate whether it is a female, a male, or a
            female that has already mated. From these signals he determines whether to court.</p>
          <p>A complete wiring diagram of the male fly’s nervous system, a connectome of
            166,700 neurons and their connections, was recently published. This project converts
            that diagram into a running simulation, presents it with the chemical cues of a
            partner, and reads its decision from the neurons that initiate courtship song. Three questions guide the
            study.</p>
          <ul>
            <li><b>Is the wiring sufficient?</b> Whether the connectome alone reproduces the fly’s choice, or requires
              mechanisms the diagram does not record.</li>
            <li><b>Where is the decision made?</b> Whether a single region decides, or several pathways connect the
              senses to the song.</li>
            <li><b>What kind of process produces it?</b> Removing components and presenting conflicting cues should
              reveal how the choice is computed.</li>
          </ul>
          <p>The significance of the project lies in access, since a complete nervous system performing a natural
            behaviour can now be simulated and dissected in ways a living animal does not permit. This makes it possible to test a
            central question in cognitive science, namely how much of a decision is determined by neural wiring
            alone.</p>
          <Refs papers={['berg2026']} />
        </Sec>

        <Sec id="fly" n="2" title="The fruit fly and its courtship">
          <p>The fruit fly (<i>Drosophila melanogaster</i>) is among the most extensively
            studied animals in biology, as its genes are readily manipulated and its behaviour is straightforward to
            measure. Its courtship is innate, because two genes, fruitless and doublesex, build the
            male-specific parts of the nervous system that control it, so a male performs the ritual without having to
            learn it.</p>
          <p>Courtship follows a short sequence. The male follows the other fly and{' '}
            taps it with a foreleg, where taste cells sample the chemicals on its
            body. If he proceeds, he extends and vibrates one wing to produce a courtship song, then
            licks and attempts to mate. Males court virgin females readily,{' '}
            mated females considerably less, and other males rarely.</p>
          <p>Each tap therefore constitutes a discrete decision. Experiments have shown that whether a tap initiates
            courtship is partly stochastic, comparable to a weighted coin flip whose odds are set by the male’s
            motivational state. This is the decision the project simulates. Each encounter consists of half a second of
            chemical cues followed by a half-second tap, and is scored as a “yes” if the song neurons fire during the
            tap.</p>
          <HomeFig name="encounter" alt="Spikes over one simulated encounter: the female-scent taste cells, P1 and the song command neurons are silent before contact and fire during the tap">
            One simulated encounter with a virgin female, chosen because he sang (seed 0). These three groups are
            silent in the half second before contact. During the tap the female-scent taste cells fire, P1 follows, and the song command
            neurons fire 70 ms in, which counts as a yes. Each row shows spikes per 10 ms, scaled to its own peak.
          </HomeFig>
          <Refs papers={['rings2019', 'vonphilipsborn2011', 'zhang2018']} />
        </Sec>

        <Sec id="chemistry" n="3" title="Neurochemistry of the decision">
          <p>Neurons communicate through brief electrical pulses called spikes. At each{' '}
            synapse, the junction between two neurons, the sending neuron releases a chemical
            messenger, a neurotransmitter, that either promotes or suppresses spiking in the
            receiving neuron. In other words, it excites or inhibits it. The model assigns each connection
            a sign from its transmitter, so acetylcholine is excitatory, while GABA and{' '}
            glutamate are inhibitory, except where experiments have shown the cells to be
            excitatory.</p>
          <p>The courtship decision proceeds along a short chain of cell groups embedded within the full brain, mapped on
            the <a href="#/circuit">Circuit</a> page.</p>
          <ol>
            <li><b>Sense.</b> The female pheromone 7,11-HD excites{' '}
              female-scent taste cells on the male’s forelegs. Male cues arrive through{' '}
              male-scent taste cells, bitter / male-mark taste cells, and{' '}
              smell neurons on the antenna that detect the male scent{' '}
              cVA.</li>
            <li><b>Weigh.</b> Two relays carry these signals inward. The go relay transmits the
              female signal and excites the decision centre, whereas the brake relay, driven by both
              female and male signals, inhibits it.</li>
            <li><b>Decide.</b> The decision centre, P1, is a cluster of male-specific neurons. On each
              tap, excitation from the go relay competes with inhibition from the brake relay at P1.</li>
            <li><b>Act.</b> P1 drives the song command neurons, which project to the{' '}
              nerve cord and initiate the wing song.</li>
          </ol>
          <HomeFig name="stages" alt="Four views of the male fly's central nervous system in grey, each with one stage of the circuit in colour">
            The four stages in the connectome, from senses to song. Each panel is the whole male nervous system in grey
            with one stage in colour. Sensory neurons are drawn where they release their signal, since their cell bodies
            lie outside the brain and nerve cord. The full map is on the <a href="#/circuit">Circuit</a> page.
          </HomeFig>
          <p>Beyond fast signalling, neuromodulators adjust how strongly neurons respond. In a
            motivated male, dopamine reduces P1’s <NoGloss>sensitivity</NoGloss> to the brake, so a larger fraction of
            taps succeed. Males lacking octopamine court other males in addition to females, and
            repeated exposure to alcohol likewise increases male-male courtship, which the model’s alcohol-like condition
            copies by scaling the strength of GABA. Each of these effects can be reproduced in the model individually.</p>
          <Refs papers={['toda2012', 'miyamoto2008', 'kurtovic2007', 'clowney2015', 'kallman2015', 'zhang2018', 'certel2007', 'lee2008', 'shiu2024']} />
        </Sec>

        <Sec id="history" n="4" title="Historical background">
          <p><b>From genes to circuits.</b> Fly courtship became a model system for studying how the brain converts
            sensory input into behaviour after researchers established that two genes, fruitless and doublesex, build the
            male’s courtship circuitry. Tracing the cells that express these genes led to P1, a cluster that can trigger
            courtship when artificially activated, and in 2011 to the descending neurons that initiate the song. Studies
            in 2015 traced the go and brake relays onto P1, and a 2018 study showed how dopamine biases the competition
            between them on each tap.</p>
          <p><b>Wiring diagrams.</b> The first complete nervous-system map, of the roundworm <i>C. elegans</i>, was
            reconstructed from <T id="em">electron-microscope</T> images in the mid-1980s and contains 302 neurons.
            Mapping an adult fly brain required several further decades. The FlyWire adult brain, with more than 125,000
            neurons and 50 million connections, was subsequently completed, and in 2024 it was converted into a
            whole-brain simulation that accurately predicted which neurons respond to tastes.</p>
          <p><b>The male fly.</b> In 2026 the MaleCNS project published the first complete connectome of a male fly’s
            central nervous system, with the brain and nerve cord combined into 166,700 neurons fully annotated by cell type. As a
            male connectome, it contains the courtship circuitry, and it is the map this project simulates. No mammal is
            mapped this completely. The largest maps of a mammal brain each cover about a cubic millimetre, a fragment of
            human cortex holding some 57,000 cells, about a third of them neurons{' '}<Cite paper="shapsoncoe2024" /> from a brain of about 86 billion
            neurons{' '}<Cite paper="azevedo2009" />, and a piece of mouse visual cortex{' '}<Cite paper="microns2025" />{' '}
            from a brain of about 71 million neurons{' '}<Cite paper="herculanohouzel2006" />.</p>
          <Refs papers={['rings2019', 'vonphilipsborn2011', 'clowney2015', 'kallman2015', 'zhang2018', 'bargmann2013', 'shiu2024', 'berg2026',
            'shapsoncoe2024', 'azevedo2009', 'microns2025', 'herculanohouzel2006']} />
        </Sec>

        <Sec id="simulation" n="5" title={SECTIONS[4][1]}>
          <p>An artificial neural network is a computing model built from many simple units joined by weighted
            connections, an idea borrowed from neurons and synapses. In machine learning, the weights start at arbitrary
            values and are adjusted over many labelled examples, each adjustment reducing the network’s error, until its
            outputs match the labels{' '}<Cite paper="lecun2015" />. What the trained network knows is then held in its
            weights.</p>
          <p>This model works the other way round. Its units are the fly’s own neurons, and its weights come from the
            measured wiring rather than from training, so nothing is learned while it runs. In the words of Timothy Rogers
            and James McClelland, reviewing 25 years of neural network models of cognition, “the knowledge is in the
            connections”{' '}<Cite paper="rogers2014" extra="p. 1039" />, and the study asks whether those connections are
            enough. The few numbers fitted to fly results rather than measured are marked on the{' '}
            <a href="#/parameters">Parameters</a> page.</p>
          <p>A connectome is produced by sectioning a nervous system into extremely thin slices, imaging each under an
            electron microscope, and tracing every neuron and synapse through the resulting stack. The output is
            effectively a table recording which neurons connect, through how many synapses, and which transmitter each
            neuron releases.</p>
          <p>To simulate this table, each neuron is modelled as a leaky integrate-and-fire unit,
            following the approach of a 2024 whole-brain study. Incoming spikes accumulate charge, the charge gradually
            decays, and the neuron spikes once it crosses a threshold. The influence of one neuron on another, its{' '}
            synaptic weight, is the number of synapses between them multiplied by the transmitter
            sign and a single scaling factor shared across the brain.</p>
          <HomeFig name="neuron" alt="Input spikes above a voltage trace that rises with each input, leaks back toward rest, and spikes when it crosses threshold">
            <NeuronCaption />
          </HomeFig>
          <p>Only the sensory neurons are driven, using <T id="poisson">random spikes</T> at rates
            measured in real flies. The female-scent taste cells, for instance, fire at approximately 60 spikes per
            second on contact with the pheromone. All downstream activity, through to the song neurons, is determined
            by the wiring. Each encounter is repeated about 200 times with different seeds, as the
            random input makes each run differ slightly, much as the outcome of real taps varies. A single encounter can be
            run live on the <a href="#/dashboard">Dashboard</a>.</p>
          <Refs papers={['shiu2024', 'gerstner2014', 'toda2012']} />
        </Sec>

        <Sec id="made" n="6" title="Implementation">
          <p>The system was built with a focus on modularity, reproducibility and traceability.</p>
          <ul>
            <li><b>Language and data.</b> Implemented in Python. The connectome is loaded from the published MaleCNS
              tables, pinned to a single version and verified by checksum before use.</li>
            <li><b>Simulation engines.</b> A reference engine is built on Brian2, an established
              neural simulator. A custom engine runs many encounters in parallel on a GPU, and on a
              test network it reproduces Brian2’s output spike for spike.</li>
            <li><b>Modular architecture.</b> The code is divided into independent <NoGloss>modules (connectome, engine, stimuli,
              conditions, readouts, analysis)</NoGloss> that communicate only through a small core. Every modification to the
              brain is declared as a named condition and recorded with each run.</li>
            <li><b>Parameter traceability.</b> The ledger records every number the model uses
              alongside the paper it was taken from, or marks it as fitted. Modelling choices that
              the data leave open are documented as scaffolds.</li>
            <li><b>Testing.</b> Several hundred automated tests verify the code, the ledger’s sources and the
              specification on every change.</li>
            <li><b>Application.</b> This interface is built with React and TypeScript and communicates with a local
              Python server (FastAPI) that runs live encounters on the GPU in a few seconds.</li>
            <li><b>AI assistance.</b> Claude Code, an AI coding assistant, helped write the code and tests.</li>
          </ul>
          <p className="refs">Further detail is given in the <a href="#/parameters">Parameters</a>, <a href="#/limitations">Limitations</a> and <a href="#/references">References</a> pages.</p>
        </Sec>

        <Sec id="cogsci" n="7" title="Cognitive science framing">
          <p>Cognitive science studies how minds transform information into behaviour. Insects
            provide an increasingly valuable test case, because despite their small brains they learn rules and concepts
            and learn from one another, and their compact nervous systems make it feasible to trace how a choice is
            computed.</p>
          <p>The project uses the three levels of analysis proposed by the vision scientist David Marr{' '}
            <Cite paper="marr1982" /> to define the scope of its claims. The{' '}
            <i>computational</i> level describes the problem the fly solves, which is courting virgin females rather than
            males or mated females. The <i>implementation</i> level is the physical substrate, namely the connectome. The
            project’s claims lie between them at the level of the algorithm, the sequence of steps
            by which chemical cues become a yes or a no. Marr observed that different algorithms fail in characteristically
            different ways when deprived of information, and lesions and conflicting cues impose
            exactly that condition.</p>
          <HomeFig name="levels" alt="Marr's three levels as three rows, computational, algorithmic and implementation, with the algorithmic row highlighted">
            Marr’s three levels of analysis, applied to the courtship decision. The study’s claims sit at the algorithmic
            level.
          </HomeFig>
          <p>Each of the study’s six hypotheses contrasts two accounts drawn from the course
            readings.</p>
          <ul>
            <li><b>Is the wiring sufficient?</b> A network alone, or a network supplemented by an additional mechanism, as
              Paul Thagard argues in his introduction to cognitive science{' '}<Cite paper="thagard2005" />.</li>
            <li><b>One decision centre or several pathways?</b> A central hub, as in most of the cognitive architectures
              (general designs for intelligent systems) reviewed by Pat Langley, John Laird and Seth Rogers{' '}
              <Cite paper="langley2009" />, or parallel layers without a central controller, as in the robots Rodney Brooks
              built at MIT’s Artificial Intelligence Laboratory{' '}<Cite paper="brooks1991" />.</li>
            <li><b>How do cues combine?</b> Summed, as in the neural network models reviewed by Timothy Rogers and James
              McClelland{' '}<Cite paper="rogers2014" />, or overridden by a single cue, as when every cue must pass in the
              satisficing rule of Herbert Simon{' '}<Cite paper="simon1996" /> (additive vs veto).</li>
            <li><b>What does an internal state alter?</b> Under signal detection theory{' '}<Cite paper="bechtel1998" />, a
              state may
              change the male’s willingness to respond (criterion), or his ability to discriminate between partners
              (sensitivity).</li>
            <li>In addition, the study asks whether the model chooses like a fly at all, and whether each tap is
              independent or carries memory.</li>
          </ul>
          <p>Before any simulation was run, a table specified what each possible outcome would imply for each account,
            preventing the interpretation from being adjusted after the fact.</p>
          <Refs papers={['perry2017', 'giurfa2013', 'marr1982', 'thagard2005', 'langley2009', 'brooks1991', 'rogers2014',
            'simon1996', 'bechtel1998']} />
        </Sec>

        <Sec id="tested" n="8" title="Evaluation">
          <ul>
            <li><b>Calibration before testing.</b> Known fly results were partitioned before any modification into a{' '}
              calibration set on which the model could be tuned, and a{' '}
              held-out test set reserved for a single final evaluation. Only the held-out set is
              treated as validation.</li>
            <li><b>Documented interventions.</b> The model is evaluated on wiring alone and with
              mechanisms added one at a time. Each mechanism replicates a published experiment, matching its cell
              types, direction of effect and magnitude. The dopamine mechanism follows the 2018 tap study, with its
              strength fitted to the rate observed in real flies.</li>
            <li><b>Lesions.</b> Silencing the output of a cell group, as is done experimentally in real flies,
              identifies which components the decision requires.</li>
            <li><b>Complete reporting.</b> Each condition is run about 200 times and every run is reported, and each{' '}
              yes rate is accompanied by a confidence interval.</li>
            <li><b>Model, not fly.</b> The readout is the song command neurons. Results describe the model, and any
              disagreement between model and fly is reported as a finding.</li>
          </ul>
          <Refs papers={['zhang2018']} />
        </Sec>

        <Sec id="found" n="9" title="Results">
          <Found d={d} failed={failed} />
          <HomeFig name="results" alt="Bar charts of song per tap: each partner with the wiring alone and with dopamine, and silencing P1 or the brake relay">
            Share of about 200 encounters in which the male sang, with 95% intervals. Left, each partner with the wiring
            alone and with dopamine. Right, silencing P1 or the brake relay. The right chart is a separate set of 200
            encounters with different random seeds{d ? <>, in which the intact model sings on {P(headline(d).p1F[0])} of
            taps with a virgin female and {P(headline(d).p1M[0])} with a male</> : null}.
          </HomeFig>
          <p className="refs">Each hypothesis, with its evidence and figures, is set out on the{' '}
            <a href="#/findings">Findings</a> page.</p>
        </Sec>

        <Sec id="limits" n="10" title="Limitations">
          <ul>
            <li>The model fails all three held-out fly results and therefore does not yet capture how males avoid
              courting other males.</li>
            <li>Whether a connection is excitatory or inhibitory is inferred from its transmitter rather than
              measured.</li>
            <li>Each neuron is modelled as a single point without morphology, and a single weight scale applies across
              the brain.</li>
            <li>The dopamine strength was fitted to a behavioural result rather than measured.</li>
            <li>Connections are fixed, so the model cannot learn from or retain experience, such as rejection.</li>
            <li>The route by which male cues reach the song without P1 has not been traced and may reflect a gap in the
              model’s wiring.</li>
            <li>A small moving dot activates the model’s looming-detector neurons (LPLC2), to which
              real LPLC2 neurons do not respond, which makes this a known model error.</li>
          </ul>
          <p className="refs">The full list, with proposed remedies, is on the <a href="#/limitations">Limitations</a> page.</p>
        </Sec>

        <Sec id="explore" n="11" title="Application pages">
          <div className="home-cards">
            {PAGE_CARDS.map((c) => c.href
              ? <a key={c.title} className="home-card" href={c.href}><b>{c.title}</b><span>{c.text}</span></a>
              : <div key={c.title} className="home-card off"><b>{c.title}</b><span>{c.text}</span></div>)}
          </div>
          <p className="small muted">CS 6795 Cognitive Science, Georgia Institute of Technology, Fall 2026. Runs on this computer only. Dating profiles have no scientific basis, solely for presentation purposes.</p>
        </Sec>
      </Glossed></main>
    </div>
  )
}
