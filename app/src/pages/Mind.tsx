// The "Mind of the fly" page (DEC-047, DEC-049, rebuilt as one argument by DEC-053 from mockup E, 2026-11-30):
// a main finding, five questions that build toward it, and each question in depth with an interactive figure drawn
// from the saved results (GET /api/mind). The text follows the report's voice. Every number on the page comes from
// the payload; sentences are copy, and no verdict is stronger than its scored items. The page scrolls.
import { useEffect, useState, type ReactNode } from 'react'
import * as api from '../api'
import { PageHead, Rail, Sec, useActiveSection } from '../components/Page'
import { Glossed } from '../components/Term'
import { Cite, CiteText } from '../components/Cite'
import type { MindCell, MindPayload } from '../types'
import { pct } from '../components/mind/figkit'
import { CueFig, DialFig, HeldOutFig, LadderFig, LesionFig, SdtFig, cellsOf, type Lesion, type SdtPoint }
  from '../components/mind/interactive'
import RateDots from '../components/mind/RateDots'
import HeldOutPairs from '../components/mind/HeldOutPairs'
import ComboLattice from '../components/mind/ComboLattice'
import HeldOutFit from '../components/mind/HeldOutFit'
import LesionBars from '../components/mind/LesionBars'
import SpikeBars from '../components/mind/SpikeBars'
import GainCurve from '../components/mind/GainCurve'
import SdtPlane from '../components/mind/SdtPlane'
import VisionPanel from '../components/mind/VisionPanel'

type Tone = 'yes' | 'mix' | 'tie'

/** How often the page asks again for its data while the server is down. */
export const RETRY_MS = 4000

const LES = 'h2_lesions_m2_da_cva_f1', TEST = 'h0_test_m2_cva_da_f1', COMBOS = 'h1_combos_m2_cva_da_fa'
const yesOf = (cells: MindCell[], profile: string) => cells.find((c) => c.profile === profile)?.yes ?? null
const p = (v: number | null | undefined) => (v == null ? 'n/a' : pct(v))
const z = (v: number | undefined) => (v == null ? 'n/a' : `${Math.abs(v).toFixed(2)} z`)
/** An SDT verdict in a sentence: 'unchanged' and 'changed' stand as they are; 'can't tell' cannot be read. */
const said = (verdict: string | undefined, verb = false) =>
  verdict === "can't tell" ? (verb ? 'cannot be read' : 'unreadable') : verb ? `is ${verdict ?? 'n/a'}` : (verdict ?? 'n/a')
const go = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' })

function Answer({ tone, label, children }: { tone: Tone; label: string; children: ReactNode }) {
  return <div className={`answer a-${tone}`}><span className="v">{label}</span><div>{children}</div></div>
}

function Rivals({ a, b }: { a: [string, string, string, string, string]; b: [string, string, string, string, string] }) {
  const card = ([cls, badge, h, who, txt]: [string, string, string, string, string]) => (
    <div className={`rv ${cls}`}><span className="badge">{badge}</span><h4>{h}</h4><div className="who"><CiteText text={who} /></div>{txt}</div>)
  return <div className="rivals">{card(a)}<div className="vs">vs</div>{card(b)}</div>
}

function Fig({ title, hint, caption, files, children }: { title: string; hint?: string; caption: ReactNode; files: string[];
  children: ReactNode }) {
  return (
    <figure className="fig">
      <div className="ft"><b>{title}</b>{hint && <span>{hint}</span>}</div>
      {children}
      <figcaption>{caption} {files.map((f) => <a key={f} className="src" href={`#/sources/result/${f}`}>{f}</a>)}</figcaption>
    </figure>
  )
}

const Label = ({ children }: { children: ReactNode }) => <div className="lbl2">{children}</div>
const Run = ({ children }: { children: ReactNode }) => <span className="run">{children}</span>
const Next = ({ to, children }: { to: string; children: ReactNode }) =>
  <a className="next" href="#/mind" onClick={(e) => { e.preventDefault(); go(to) }}>{children} ↓</a>
const Unavailable = () => <p className="muted small">Saved results are unavailable until the app server is started.</p>

const QUESTIONS: [string, string, string, Tone][] = [
  ['s1', '1', 'Can the wiring alone choose?', 'yes'], ['s2', '2', 'What does it need?', 'yes'],
  ['s3', '3', 'Where is the choice made?', 'mix'], ['s4', '4', 'What does the hub weigh?', 'tie'],
  ['s5', '5', 'Does it choose like a fly?', 'mix'],
]
/** A scored item's source as the saved results give it, without the decision-record and issue references
 *  ("(DEC-022)", "; DEC-028", "ISS-011, ") that belong to the project's records, not to the page (group C). */
export function withoutDevRefs(s: string): string {
  return s.replace(/\s*\((?:(?:DEC|ISS)-\d{3}(?:,\s*)?)+\)/g, '').replace(/[;,]\s*(?:DEC|ISS)-\d{3}\b/g, '')
    .replace(/\b(?:DEC|ISS)-\d{3}[;,]\s*/g, '')
}

const SHORT = ['No, it gets it backwards', 'A chemical state', 'One hub, one exception', 'Few cues, form unclear', 'Partly']

export default function Mind() {
  const [d, setD] = useState<MindPayload | null>(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {                       // retries until the server is up, like the app's other data
    let done = false
    const load = () => { if (!done) api.getMind().then((x) => { done = true; setD(x); setFailed(false) }).catch(() => setFailed(true)) }
    load()
    const t = setInterval(load, RETRY_MS)
    return () => { done = true; clearInterval(t) }
  }, [])
  const active = useActiveSection('.sec, #top', [d, failed]) || 'top'

  const v = d ? derive(d) : null
  return (
    <div className="page mind">
      <Rail label="Five questions" active={active} items={[
        { id: 'top', k: '', title: 'Overview' },
        ...QUESTIONS.map(([id, k, q, tone], i) => ({ id, k, title: <>{q}<small>{SHORT[i]}</small></>,
          extra: <span className={`dot d-${tone}`} /> })),
        { id: 'end', k: '→', title: 'What this means' },
      ]}>
        <div className="legend"><span className="dot d-yes" /> clear answer <span className="dot d-mix" /> partly<br />
          <span className="dot d-tie" /> can’t tell</div>
      </Rail>
      <main><Glossed>
        <div id="top">
          <PageHead kicker="Findings · mind of the fly" title="Is a fly’s choice to court a reflex?" byline
            summary={<p>Cognitive science has long treated insect behavior as the simplest case of a mind, often
            describing it as a reflex that responds to the environment and little more. Paul Thagard, in his introduction to cognitive science, sets “simplistic,
            insectlike responses” against human tasks that “go far beyond mere response to the environment”{' '}
            <Cite paper="thagard2005" extra="p. 197" />, while insect
            researchers now argue that the reflex-machine view is outdated{' '}<Cite paper="chittka2019" />. This page puts
            that debate to a simulation of the complete male fruit-fly nervous system as it decides whether to court the
            fly it has just touched.</p>} />
          <div className="thesis"><span className="lbl">Main finding</span>
            <p>The simulated fly’s choice is not a reflex. It runs through one central decision hub, and an internal
              chemical state, not the cues alone, determines whether that hub says yes. The wiring supplies the hub, but
              not the state.</p></div>
          <div className="score">
            {QUESTIONS.map(([id, k, q, tone], i) => (
              <a key={id} href="#/mind" onClick={(e) => { e.preventDefault(); go(id) }}>
                <span className="k">{k}</span><span className="q2">{q}</span>
                <span className="big-k">{v ? v.keys[i][0] : '…'}</span><span className="kc">{v ? v.keys[i][1] : ''}</span>
                <span className={`v v-${tone}`}><span className={`dot d-${tone}`} />{SHORT[i]}</span></a>
            ))}
          </div>
          <p className="cap">Claims concern the model, a leaky integrate-and-fire simulation of the MaleCNS connectome
            (166,700 neurons) driven only through its sensory neurons. Following the vision scientist David Marr{' '}<Cite paper="marr1982" />, the connectome is the
            implementation, and the claims concern the algorithm it runs. Rates are per tap at the high cue rate.</p>
        </div>

        <Sec id="s1" panel="mindQ1" n="1" title="Can the wiring alone make the choice?" tags="H4 · H0">
          {!d || !v ? (failed ? <Unavailable /> : null) : (<>
            <Answer tone="yes" label="Clear answer">No. Run on its wiring alone, the brain chooses the reverse of a fly, and at
              no stage does the wiring by itself prefer females over males.</Answer>
            <Label>Objective</Label>
            <p>It is easy to assume that a complete wiring diagram contains everything a brain needs to decide.
              Connectionist (neural network) models make this claim directly. Timothy Rogers and James McClelland, reviewing 25 years
              of such models, put it as “the knowledge is in the connections”{' '}<Cite paper="rogers2014" extra="p. 1039" />. A connectome
              records which neurons connect and how many synapses join them, but it does not record which synapses excite
              and which inhibit, the electrical synapses between cells, or the chemicals that tune neurons over time.</p>
            <Label>Hypothesis</Label>
            <Rivals a={['lose', 'rejected', 'The wiring is enough', 'Rogers and McClelland 2014, section 3.2.4',
              'If knowledge resides in the connections, the bare connectome should prefer virgin females, as real flies do.']}
              b={['win', 'supported', 'The wiring needs a supplement', 'Thagard 2005, pp. 155-157',
                'Whether a neuron fires “is not just a function of neurons that have synaptic inputs to it,” so documented chemistry should be required.']} />
            <Fig title="Fig. 1 · From bare wiring to a fly-like choice"
              caption={<>Yes rate per tap for each partner as documented corrections are added, each step keeping the ones
                before it. The purple tick marks the wild-type fly. † contains a fitted number. The first four steps come
                from the original ladder runs, the last two from the rebuilt model.</>}
              files={['score_m0', 'score_m0a', 'score_m1', 'score_m2', 'calibration_m2_cva_fa', 'calibration_m2_cva_da_fa']}>
              <LadderFig ladder={d.ladder ?? []} flyTarget={d.h4.fly.target} /></Fig>
            <Label>Findings</Label>
            <p><Run>Wiring alone:</Run> The bare connectome sings to males and mated females on every tap and never to virgin
              females. The female-pheromone sensory cells release glutamate, which the model treats as inhibitory, so the
              strongest attractive cue in courtship silences the decision rather than driving it.</p>
            <p><Run>Partial corrections:</Run> Adding resting activity, electrical synapses, and excitatory receptor signs
              restores song to virgins ({p(v.m2.virgin)}) but does not remove it from males ({p(v.m2.male)}). The model still
              sings to nearly every partner, so the corrections add sensitivity without adding selectivity.</p>
            <p><Run>Corrected baseline:</Run> With the remaining corrections, song falls to {p(v.wire.virgin)} for virgins and
              {' '}{p(v.wire.male)} for males. The model now resembles a fly that cannot sense dopamine ({p(d.h4.fly.no_dopamine)},{' '}
              <Cite paper="zhang2018" extra="Table S1" />), but it still holds no preference. Shuffling the wiring abolishes
              song entirely ({d.tally.shuffled?.k ?? 'n/a'} of {d.tally.shuffled?.n ?? 'n/a'} taps), confirming that the behavior depends on
              this particular wiring.</p>
            <p className="lim">Limitations: the steps before the corrected baseline come from earlier runs, made before the model was corrected, and the
              corrected baseline bundles several changes, so the figure shows a progression rather than one change per step.</p>
            <Next to="s2">A corrected wiring that sings to no one has no preference. What would give it one?</Next>
          </>)}
        </Sec>

        <Sec id="s2" panel="mindQ2" n="2" title="What does the wiring need?" tags="H4 · H5 · H3">
          {!d || !v ? (failed ? <Unavailable /> : null) : (<>
            <Answer tone="yes" label="Clear answer">An internal chemical state. One documented dopamine mechanism turns the
              indifferent wiring into one that prefers virgin females, so the same cues produce different choices depending
              on the state.</Answer>
            <Label>Objective</Label>
            <p>A reflex gives the same response to the same stimulus. If identical cues produce different choices depending
              on an internal state, the decision cannot be a reflex. In real flies, dopamine makes the P1 decision cells less
              sensitive to inhibition from mAL neurons, raising the chance that a single tap starts courtship{' '}
              <Cite paper="zhang2018" />. Signal detection theory separates two ways such a state can act{' '}
              <Cite paper="bechtel1998" />, lowering the threshold for every partner or widening the gap between female and male.</p>
            <Label>Hypothesis</Label>
            <Rivals a={['lose', 'rejected', 'Willingness only', '(Zhang et al. 2018, Fig. 3D)',
              'Dopamine should lower the decision criterion for every partner while leaving discrimination unchanged.']}
              b={['win', 'descriptive', 'Discrimination too', '(Zhang et al. 2018, Fig. 4) and (Certel et al. 2007)',
                'Dopamine should also widen the gap between virgin female and male.']} />
            <div className="two even">
              <Fig title="Fig. 2 · Dopamine as a dial"
                caption={<>The gain on mAL’s inhibition of P1 is fitted so that virgins reach the wild-type fly’s{' '}
                  {p(d.h4.fly.target)}. Purple lines mark the fly at {p(d.h4.fly.no_dopamine)} and {p(d.h4.fly.target)}{' '}
                  <Cite paper="zhang2018" extra="Table S1" />. The sweep predates the cVA gain.</>}
                files={['h4_fit_h4_sweep_m2', 'calibration_m2_cva_da_fa']}>
                <DialFig sweep={d.h4.sweep.point_1} fitted={d.h4.fit ? { g: d.h4.fit.g, yes: v.da.virgin ?? 0 } : null}
                  flyNone={d.h4.fly.no_dopamine} flyTarget={d.h4.fly.target} /></Fig>
              <Fig title="Fig. 3 · Willingness vs. discrimination"
                caption={<>Signal detection between virgin female (signal) and male (noise). Right is better discrimination,
                  and down is more willing. The shaded square marks ±{d.h5.smallest_change_z} z around the fitted state, the
                  smallest change the study reads.</>}
                files={['decision_f1_wiring', 'decision_f1_da']}>
                <SdtFig points={v.sdt} smallest={d.h5.smallest_change_z} /></Fig>
            </div>
            <Label>Findings</Label>
            <p><Run>Preference:</Run> Dopamine raises song to virgin females from {p(v.wire.virgin)} to {p(v.da.virgin)}, while
              song to males does not move ({p(v.wire.male)} to {p(v.da.male)}). Mated females rise only to {p(v.da.mated)} and
              no partner stays at {p(v.da.none)}, none of which were fitted.</p>
            <p><Run>Dose:</Run> Song to virgins climbs steadily as the inhibition is lifted, from {p(v.sweepEnds[0])} at full
              inhibition to {p(v.sweepEnds[1])} at none. Removing the inhibition entirely produces{' '}
              {v.ratio?.toFixed(1) ?? 'n/a'} times more song in the model, compared with {d.h4.fly.ratio.toFixed(1)} times in
              flies.</p>
            <p><Run>Willingness and discrimination:</Run> Moving from the corrected wiring to the fully disinhibited state
              lowers the criterion by {z(v.wireSdt?.c.change)} and raises sensitivity by {z(v.wireSdt?.d.change)}. The model
              becomes both more willing and more discriminating, rather than only more willing. Within the fitted dopamine
              state, removing the remaining inhibition leaves willingness {said(v.daSdt?.c.verdict)}, and its effect on
              discrimination {said(v.daSdt?.d.verdict, true)}. Removing octopamine leaves willingness{' '}
              {said(v.oaSdt?.c.verdict)} and discrimination {said(v.oaSdt?.d.verdict)}.</p>
            <p className="lim">Limitations: the effect appears at the high cue rate only, as the low rate keeps every partner
              near its floor. The dopamine gain is fitted, not measured, and the signal-detection comparison from the wiring
              is descriptive rather than a pre-specified test. Whether the state carries across taps (H3) was not tested, since the
              model resets between taps and its synapses never change <Cite paper="keleman2012" />.</p>
            <Next to="s3">Dopamine acts on one cell type, P1. Is P1 where the choice is made?</Next>
          </>)}
        </Sec>

        <Sec id="s3" panel="mindQ3" n="3" title="Where is the choice made?" tags="H2">
          {!d || !v ? (failed ? <Unavailable /> : null) : (<>
            <Answer tone="mix" label="Partly">In one hub. Silencing P1 removes the choice to court females
              entirely, while one pheromone, cVA, still reaches the song neurons by a route around it.</Answer>
            <Label>Objective</Label>
            <p>Rodney Brooks, a roboticist at MIT’s Artificial Intelligence Laboratory, built intelligent behavior from layers
              that each connect a sense directly to an action, with “no central locus of control”{' '}<Cite paper="brooks1991" />.
              Pat Langley, John Laird and Seth Rogers, reviewing cognitive architectures (general designs for intelligent
              systems), note instead that most route their decisions through “one or a few decision modules”{' '}
              <Cite paper="langley2009" />. Marr argued that different algorithms “fail in radically different ways” when
              deprived of information{' '}<Cite paper="marr1982" extra="p. 26" />, so silencing parts of the circuit should reveal which design the wiring implements.</p>
            <Label>Hypothesis</Label>
            <Rivals a={['part', 'one exception', 'Parallel layers', 'Brooks 1991',
              'If the decision runs through parallel layers, some cues should still drive song without P1.']}
              b={['win', 'mostly supported', 'One decision module', 'Langley et al. 2009',
                'If P1 acts as the central module, silencing it should remove song to every cue.']} />
            <Fig title="Fig. 4 · Silence a population, tap again"
              caption={<>Yes rate per tap in the dopamine state. Dashed outlines show the intact model, and the marks on the
                right compare each change with the direction reported in flies (<CiteText text="vonphilipsborn2011" />,{' '}
                <CiteText text="zhang2018" />, <CiteText text="kallman2015" />, <CiteText text="kurtovic2007" />,{' '}
                <CiteText text="miyamoto2008" />).</>}
              files={[LES, TEST]}>
              <LesionFig lesions={v.lesions} intact={v.intact} /></Fig>
            <Label>Findings</Label>
            <p><Run>P1 silenced:</Run> Song to virgin females drops from {p(v.les.p1[0])} to {p(v.les.p1[1])} and song to
              mated females from {p(v.les.p1m[0])} to {p(v.les.p1m[1])}. P1 is necessary for every female-driven yes, and
              driving three P1 types alone produces song on {p(v.p1a)} of taps. {d.tally.pc1?.pass ?? 'n/a'} of {d.tally.pc1?.n ?? 'n/a'}{' '}
              published pC1 type activations also evoke song <Cite paper="rubin2026" extra="Fig. S5D" />.</p>
            <p><Run>mAL silenced:</Run> Releasing P1’s brake raises song to virgins from {p(v.les.mal[0])} to{' '}
              {p(v.les.mal[1])}, as in flies. However, song to males does not rise ({p(v.les.malMale[0])} to{' '}
              {p(v.les.malMale[1])}), whereas flies court males more after the same loss <Cite paper="kallman2015" extra="Fig. 5D" />.</p>
            <p><Run>The exception:</Run> The small song to males survives without P1 ({p(v.les.p1Male)}) but nearly
              disappears without Or67d ({p(v.les.orMale)}). The cVA pheromone therefore reaches the song neurons through a
              route around the hub, much like a side entrance that bypasses the front desk.</p>
            <p className="lim">Limitations: a dissociation is not a module until its route is traced (Rogers and McClelland{' '}
              <Cite paper="rogers2014" extra="p. 1050" />). A cVA route around P1 has been traced, but P1 and Or67d were never silenced
              together, and the strength of that route is a fitted number.</p>
            <Next to="s4">If one hub decides, what information reaches it, and how is it combined?</Next>
          </>)}
        </Sec>

        <Sec id="s4" panel="mindQ4" n="4" title="What does the hub weigh?" tags="H1">
          {!d || !v ? (failed ? <Unavailable /> : null) : (<>
            <Answer tone="tie" label="Can’t tell">Few cues. Female taste says yes and male taste says no, Gr32a is ignored,
              and the cVA smell works in both directions. Whether the cues are summed or must each pass cannot be told.</Answer>
            <Label>Objective</Label>
            <p>Herbert Simon, in <i>The Sciences of the Artificial</i>, proposed that a behaving system may be simple inside,
              and that an alternative “satisfices if it meets aspirations along all dimensions,” with no trading between
              them{' '}<Cite paper="simon1996" extra="pp. 29-30" />. Connectionist recognition instead weighs “multiple
              individually inconclusive cues” on one scale{' '}<Cite paper="rogers2014" extra="p. 1027" />. Arthur Markman, in
              a book on how minds represent knowledge, cautions that a single set of studies rarely settles which form a mind
              uses{' '}<Cite paper="markman1999" extra="pp. 18-19" />.</p>
            <Label>Hypothesis</Label>
            <Rivals a={['tie', 'tie', 'Cues add up', 'Rogers and McClelland 2014, section 2.2',
              'An additive rule should predict mixtures held out from fitting better.']}
              b={['tie', 'tie', 'Each must pass', 'Simon 1996, satisficing',
                'A pass/fail rule should predict mixtures held out from fitting better.']} />
            <Fig title="Fig. 5 · Every cue mixture"
              caption={<>Yes rate per tap for every combination of the four cue groups in the dopamine state, from highest
                to lowest. Filled squares show which cue groups each mixture carries, in the key's colours, and a row of
                empty squares is no partner, taken from the calibration run, and held-out mixtures were not used in fitting. Held-out log-likelihood per tap, additive{' '}
                {d.h1.points['1'].additive.held_out_loglik.toFixed(3)}, pass/fail {d.h1.points['1'].veto.held_out_loglik.toFixed(3)}.</>}
              files={[COMBOS, 'checks_final']}>
              <CueFig mixtures={v.mixtures} held={v.held} /></Fig>
            <Label>Findings</Label>
            <p><Run>Few cues:</Run> Female taste drives the yes ({p(v.mixtures.f_cells_fore)}) and male taste vetoes it
              ({p(v.mixtures['f_cells_fore+m_cells_fore'])}), while Gr32a has no effect either alone or with a female.</p>
            <p><Run>A two-sided cue:</Run> The cVA smell lowers song to a female from {p(v.mixtures.f_cells_fore)} to{' '}
              {p(v.mixtures['f_cells_fore+or67d_orn'])}, yet drives song on its own ({p(v.mixtures.or67d_orn)} against{' '}
              {p(v.mixtures[''])} with no partner). Its sign depends on what else is present, which neither a summing rule nor
              a pass/fail rule can express. This reading is post hoc.</p>
            <p><Run>The rules:</Run> The two rules differ by only {d.tally.h1.gap_point_1.toFixed(3)} log-likelihood per tap
              on the held-out mixtures, which agrees with Markman’s caution that data like these rarely decide between two forms.</p>
            <Next to="s5">The model says yes to the right partner. Does it say no for the right reasons?</Next>
          </>)}
        </Sec>

        <Sec id="s5" panel="mindQ5" n="5" title="Does it choose like a fly?" tags="H0">
          {!d || !v ? (failed ? <Unavailable /> : null) : (<>
            <Answer tone="mix" label="Partly">The model says yes for fly-like reasons but says no for the wrong ones. Its
              rejection of males does not come from the senses a fly uses to reject.</Answer>
            <Label>Objective</Label>
            <p>A model that matches only the results it was tuned on explains little. Three fly results were set aside before any
              change to the model and held out to test it, and where the model fails shows which part of its algorithm
              differs.</p>
            <Fig title="Fig. 6 · Held-out tests, remove a sense the fly uses to reject"
              caption={<>Arrows run from the intact model to the model without the sense. In flies each removal raises
                courtship (<CiteText text="kurtovic2007" />, <CiteText text="miyamoto2008" />). This is the single retest
                on the final model.</>}
              files={[TEST]}>
              <HeldOutFig rows={v.heldOut} /></Fig>
            <Label>Findings</Label>
            <p><Run>Partners:</Run> In the dopamine state the model prefers virgin females to males, to mated females, and to
              cVA-scented females, as flies do ({d.tally.h0.calibration_pass} of {d.tally.h0.calibration_n} items). This was
              scored after the model had been rebuilt, so it is post hoc, and the cVA-scented result is the one the cVA gain
              was fitted on.</p>
            <p><Run>Held-out tests:</Run> {d.tally.h0.held_out_pass} of {d.tally.h0.held_out_n} pass. Section 4 explains why,
              since Gr32a is ignored and cVA excites song where in flies it suppresses courtship of males.</p>
            <p><Run>A visual error:</Run> In the vision extension, a moving dot lowers song from {p(v.dot[0])} to {p(v.dot[1])}{' '}
              through LPLC2, a visual pathway that in real flies does not respond to such a dot{' '}
              <Cite paper="stadele2020" extra="Fig. 1D" />, so this is reported as a model error.</p>
          </>)}
        </Sec>

        <section id="end" className="sec">
          <div className="sh"><span className="n">→</span><h2>What this means for cognition</h2></div>
          <p className="close">Marr described the housefly as “about five independent, rigidly inflexible, very fast
            responding systems”{' '}<Cite paper="marr1982" extra="pp. 32-35" />, an image that matches the common view of insects as reflex machines. The simulated fruit
            fly does not fit it. Its choice depends on an internal chemical state, passes through one hub that integrates the
            cues, and follows a simple rule over few inputs. In Thagard’s terms, the connectome requires a supplement rather
            than abandonment. In Marr’s terms, the wiring constrains the algorithm without settling it, since the same map
            produces the reverse choice or a fly-like one depending on chemistry it does not record.</p>
          <p className="close">These conclusions concern the model rather than the fly. The model rests on transmitter-inferred
            signs, two fitted numbers, point neurons, and fixed synapses, and it cannot learn from rejection. The{' '}
            <a href="#/limitations">Limitations</a> page lists each one.</p>
          {d && <details className="detail">
            <summary>Scoring detail for every hypothesis, with the original figures</summary>
            <div className="two">
              <Fig title="H0 · Yes rate per partner" caption="Filled dots show the fitted dopamine state, hollow dots the corrected wiring, with 95% intervals."
                files={['calibration_m2_cva_da_fa', 'calibration_m2_cva_fa']}><RateDots cells={d.h0.cells} /></Fig>
              <Fig title="H0 · Held-out pairs" caption="The single retest on the final model, run after the test set had been opened."
                files={[TEST]}><HeldOutPairs items={d.h0.held_out} /></Fig>
              <Fig title="H1 · All cue mixtures" caption="Each node is one mixture, placed by how many cue groups are on." files={[COMBOS]}>
                <ComboLattice cells={d.h1.cells} test={d.h1.test} /></Fig>
              <Fig title="H1 · Held out, observed vs predicted" caption="Ticks mark each rule's prediction." files={['checks_final']}>
                <HeldOutFit cells={d.h1.cells} test={d.h1.test} fit={d.h1.points['1']} /></Fig>
              <Fig title="H2 · Lesion bars" caption="Yes rate per tap with P1 or mAL silenced." files={[LES]}><LesionBars cells={d.h2.cells} /></Fig>
              <Fig title="H2 · Inside the hub" caption="P1 spikes per tap, each pair copying a published imaging result (post hoc)."
                files={['antenna_m2_cva_da_fa', 'calibration_m2_cva_da_fa']}><SpikeBars neural={d.h2.neural} /></Fig>
              <Fig title="H4 · Gain curve with intervals" caption={`${d.h4.item.id} is ${d.h4.item.passes === true ? 'passed' : 'not passed'} as a whole, since every scored point must pass.`}
                files={['h4_fit_h4_sweep_m2', 'checks_final']}><GainCurve {...d.h4} /></Fig>
              <Fig title="H5 · Change in criterion and sensitivity" caption="90% intervals; the shaded square is unchanged."
                files={['decision_f1_da', 'decision_f1_wiring']}>
                <SdtPlane dopamine_state={d.h5.dopamine_state} wiring={d.h5.wiring} smallest={d.h5.smallest_change_z} gain={d.h5.fitted_gain} /></Fig>
              <Fig title="H5 · Visual cue (extension)" caption="Work on the visual route stopped at this check. The Limitations page gives the reason." files={['vision_test']}>
                <VisionPanel vision={d.h5.vision} /></Fig>
            </div>
            <table className="prof"><tbody>
              <tr><th>Item</th><th>Fly result</th><th>Scored</th></tr>
              {v?.items.map((i) => <tr key={i.id}><td className="mono">{i.id}</td><td><CiteText text={withoutDevRefs(i.source)} /></td>
                <td className={i.passes === true ? 'v-yes' : i.passes === false ? 'v-no' : 'v-tie'}>
                  {i.passes === true ? 'pass' : i.passes === false ? 'fail' : String(i.passes)}</td></tr>)}
            </tbody></table>
          </details>}
          <p className="foot">Every number on this page is read from the saved results named under its figure, and every
            “?” opens that question’s sources. All seeds are reported and none are excluded.</p>
        </section>
      </Glossed></main>
    </div>
  )
}

/** Every rate the page prints, read from the payload. */
function derive(d: MindPayload) {
  const cal = (state: string) => d.h0.cells.filter((c) => c.state === state)
  const four = (cells: MindCell[]) => ({ virgin: yesOf(cells, 'virgin_female'), male: yesOf(cells, 'male'),
    mated: yesOf(cells, 'mated_female'), none: yesOf(cells, 'no_cue') })
  const wire = four(cal('wiring')), da = four(cal('dopamine'))
  const rung = (r: string) => { const cells = (d.ladder ?? []).find((x) => x.rung === r)?.cells ?? []
    return { virgin: cells.find((c) => c.profile === 'virgin_female')?.yes ?? null, male: cells.find((c) => c.profile === 'male')?.yes ?? null } }
  const m0 = rung('m0'), m2 = rung('m2')
  const intact = cellsOf(d.h2.cells, LES, 'baseline')
  const p1 = cellsOf(d.h2.cells, LES, 'lesion:p1'), mal = cellsOf(d.h2.cells, LES, 'lesion:mal')
  const or67d = cellsOf(d.h0.test_cells, TEST, 'lesion:or67d_orn'), gr32a = cellsOf(d.h0.test_cells, TEST, 'lesion:gr32a_grn')
  const lesions: Lesion[] = [
    { label: 'Intact', condition: 'baseline', cells: intact, fly: [null, null, null],
      text: 'The intact dopamine state, the baseline for every comparison.' },
    { label: 'P1 silenced', condition: 'lesion:p1', cells: p1, fly: ['down', null, null],
      text: 'Song to females vanishes, so P1 is necessary for every female-driven yes. Song to males survives, the one route that bypasses the hub.' },
    { label: 'mAL silenced', condition: 'lesion:mal', cells: mal, fly: ['up', null, 'up'],
      text: 'Releasing the brake raises song to virgins and mated females, as in flies. Males do not rise, whereas flies court males more.' },
    { label: 'Or67d silenced', condition: 'lesion:or67d_orn', cells: or67d, fly: [null, null, 'up'],
      text: 'Song to males nearly disappears, so the male song that survives P1 loss depends on the cVA smell. In flies, losing Or67d raises courtship of males about three-fold.' },
    { label: 'Gr32a silenced', condition: 'lesion:gr32a_grn', cells: gr32a, fly: [null, 'up', 'up'],
      text: 'Song to males barely changes and song to mated females falls slightly. The model largely ignores Gr32a, while in flies its loss raises courtship of males and mated females.' },
  ]
  const combos = d.h1.cells.filter((c) => c.file === COMBOS && c.point === 1)
  const mixtures: Record<string, number> = Object.fromEntries(combos.map((c) => [c.profile.replace(/^combo:/, ''), c.yes ?? 0]))
  mixtures[''] = da.none ?? 0
  const wireSdt = d.h5.wiring.dopamine.points['1']?.sdt, daSdt = d.h5.dopamine_state.dopamine.points['1']?.sdt
  const oaSdt = d.h5.dopamine_state.octopamine.points['1']?.sdt
  const sdt: SdtPoint[] = []
  if (wireSdt?.base) sdt.push({ name: 'Corrected wiring', ...wireSdt.base, kind: 'wire',
    note: `No preference. Virgins ${p(wire.virgin)}, males ${p(wire.male)}.` })
  if (daSdt?.base) sdt.push({ name: 'Fitted dopamine state', ...daSdt.base, kind: 'da',
    note: `The fitted state. Virgins ${p(da.virgin)}, males ${p(da.male)}.` })
  if (wireSdt?.state) sdt.push({ name: 'Inhibition fully removed', ...wireSdt.state, kind: 'da',
    note: `From the corrected wiring, c ${wireSdt.c.change.toFixed(2)} z and d′ +${wireSdt.d.change.toFixed(2)} z.${daSdt
      ? ` From the fitted state, c ${daSdt.c.change.toFixed(2)} z (${daSdt.c.verdict}) and d′ ${daSdt.d.change.toFixed(2)} z (${daSdt.d.verdict}).` : ''}` })
  if (oaSdt?.state) sdt.push({ name: 'Octopamine loss', ...oaSdt.state, kind: 'oa',
    note: `From the fitted state, c ${oaSdt.c.change.toFixed(2)} z (${oaSdt.c.verdict}) and d′ ${oaSdt.d.change.toFixed(2)} z (${oaSdt.d.verdict}).` })
  const testRate = (cells: MindCell[], prof: string) => yesOf(cells, prof) ?? 0
  const heldOut = [
    { label: 'Or67d removed, male partner', intact: testRate(intact, 'male'), without: testRate(or67d, 'male'), fly: 'about 3× more' },
    { label: 'Gr32a removed, male partner', intact: testRate(intact, 'male'), without: testRate(gr32a, 'male'), fly: 'more' },
    { label: 'Gr32a removed, mated female', intact: testRate(intact, 'mated_female'), without: testRate(gr32a, 'mated_female'), fly: 'more' },
  ]
  const sweep = d.h4.sweep.point_1
  const vi = d.h5.vision['TEST-VIS-INIT']['1']
  const p1a = d.h2.cells.find((c) => c.file === 'p1a_m2_cva_da_fa' && c.profile === 'p1a_activation' && c.point === 1)?.yes ?? null
  return {
    wire, da, m0, m2, intact, lesions, mixtures, sdt, wireSdt, daSdt, oaSdt, heldOut, p1a,
    held: d.h1.test.map((t) => t.replace(/^combo:/, '')),
    ratio: d.h4.item.points['1']?.ratio ?? null,
    sweepEnds: [sweep.find((r) => r[0] === 1)?.[3] ?? null, sweep.find((r) => r[0] === 0)?.[3] ?? null] as (number | null)[],
    dot: [vi?.yes_empty ?? null, vi?.yes_dot ?? null] as (number | null)[],
    les: {
      p1: [yesOf(intact, 'virgin_female'), yesOf(p1, 'virgin_female')], p1m: [yesOf(intact, 'mated_female'), yesOf(p1, 'mated_female')],
      mal: [yesOf(intact, 'virgin_female'), yesOf(mal, 'virgin_female')], malMale: [yesOf(intact, 'male'), yesOf(mal, 'male')],
      p1Male: yesOf(p1, 'male'), orMale: yesOf(or67d, 'male'),
    },
    keys: [
      [`${p(m0.virgin)} / ${p(m0.male)}`, 'virgins vs. males, the reverse of a fly'],
      [`${p(wire.virgin)} → ${p(da.virgin)}`, `virgins with dopamine, males stay at ${p(da.male)}`],
      [`${p(yesOf(intact, 'virgin_female'))} → ${p(yesOf(p1, 'virgin_female'))}`, 'virgins with P1 silenced'],
      ['Tie', 'summed vs. pass/fail rules'],
      [`${d.tally.h0.held_out_pass} of ${d.tally.h0.held_out_n}`, 'held-out tests pass'],
    ] as [string, string][],
    items: [...d.h0.calibration_items, ...d.h0.held_out, ...d.h2.items, d.h4.item, d.h5.oa_item],
  }
}
