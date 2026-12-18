// The dashboard, round 10 (plans/2026-11-28-round10-plan.md; round-9 parts, DEC-047): one screen that never scrolls.
// A header with the question and the live state; the input modules in a left rail, the output modules in a right
// rail, and the core between them: the phone and this meeting's verdict, the real brain, the flow chart and the
// caption. Under 1100 px the rails fold into a dock; under 760 px the page becomes three phone screens. Each module
// has one "?" (PanelHelp) linking into the Sources page.
import { useEffect, useRef, useState } from 'react'
import BrainStage from '../components/BrainStage'
import CaptionBar from '../components/CaptionBar'
import EyeWindow, { SCENE_PHRASE } from '../components/EyeWindow'
import { SensesCard, StateKnobs, TransmitterTotals } from '../components/Panels'
import Phone from '../components/Phone'
import { Activity, GoBrake, Raster } from '../components/RightColumn'
import Verdict from '../components/Verdict'
import { dockPick, modeFor, type Mode } from '../layout10'
import { profileFor } from '../profiles'
import { useApp } from '../store'
import type { Layout } from '../types'

function useWidth(ref: React.RefObject<HTMLDivElement | null>): number {
  const [w, setW] = useState(typeof window === 'undefined' ? 1280 : window.innerWidth)
  useEffect(() => {
    const el = ref.current
    if (!el || typeof ResizeObserver === 'undefined') return
    const ro = new ResizeObserver(([e]) => setW(e.contentRect.width))
    ro.observe(el)
    return () => ro.disconnect()
  }, [ref])
  return w
}

/** The live state in the header: who he meets, his dopamine state, any cuts or drug, and the seed. */
export function StateLine() {
  const { cues, state, knobs, seed } = useApp()
  const fitted = knobs?.state.find((k) => k.id === 'dopamine_gain')?.fitted
  const g = state.dopamine_gain
  const dop = g === null || g === undefined ? 'wiring alone' : fitted !== undefined && Math.abs(g - fitted) < 1e-9
    ? `${g} (fitted)` : String(g)
  const cuts = [...(state.lesions ?? []).map((l) => (l === 'mal' ? 'mAL' : l === 'p1' ? 'P1' : 'antennae')),
    ...(state.octopamine_lesion ? ['octopamine'] : [])]
  return (
    <span className="state">
      <span>meeting <b>{profileFor(cues).name}</b></span>
      <span>dopamine <b>{dop}</b></span>
      {state.gaba_gain ? <span>GABA <b>×{state.gaba_gain}</b></span> : null}
      {cuts.length ? <span>cut <b>{cuts.join(', ')}</b></span> : null}
      {state.scene ? <span>sees <b>{SCENE_PHRASE[state.scene] ?? state.scene}</b></span> : null}
      <span>seed <b>{seed}</b></span>
    </span>
  )
}

type ModId = 'senses' | 'eyes' | 'state' | 'activity' | 'tug' | 'raster' | 'chem'
const MODS: [ModId, string, 'in' | 'out'][] = [['senses', 'Her signals', 'in'], ['eyes', 'His eyes', 'in'],
  ['state', 'His brain state', 'in'], ['activity', 'Activity', 'out'], ['tug', 'Go vs brake', 'out'],
  ['raster', 'Decision cells', 'out'], ['chem', 'Messengers', 'out']]
const SIDES = Object.fromEntries(MODS.map(([id, , side]) => [id, side])) as Record<ModId, 'in' | 'out'>
type Screen = 'meet' | 'brain' | 'details'
const SCREENS: [Screen, string, string][] = [['meet', '♥', 'Meet'], ['brain', '◉', 'His brain'], ['details', '▤', 'Details']]

export default function Dashboard({ layout }: { layout: Layout | null }) {
  const { result, frame, state } = useApp()
  const box = useRef<HTMLDivElement>(null)
  const mode: Mode = modeFor(useWidth(box))
  const [dock, setDock] = useState<[string, string]>(['senses', 'activity'])
  const [screen, setScreen] = useState<Screen>('meet')
  const [detail, setDetail] = useState<ModId>('activity')
  const mods: Record<ModId, React.ReactNode> = {
    senses: <SensesCard key="senses" result={result} frame={frame} />,
    eyes: <EyeWindow key="eyes" scene={state.scene} result={result} frame={frame} />,
    state: <StateKnobs key="state" />,
    activity: <Activity key="activity" result={result} frame={frame} />,
    tug: <GoBrake key="tug" result={result} frame={frame} />,
    raster: <Raster key="raster" result={result} frame={frame} layout={layout} />,
    chem: <TransmitterTotals key="chem" result={result} frame={frame} />,
  }
  const side = (s: 'in' | 'out') => MODS.filter(([, , x]) => x === s).map(([id]) => mods[id])
  const phone = mode === 'phone'
  return (
    <div className="r10" ref={box} data-mode={mode}>
      <div className="shell">
        <header className="head">
          <span className="ask"><b>Can a wiring diagram decide?</b> A male fly's whole nervous system (MaleCNS v1.0)
            meets a potential mate. The profiles are made up, but the brain is real.</span>
          <StateLine />
        </header>
        {mode === 'desk' && <aside className="rail left">{side('in')}</aside>}
        <main className="core">
          {phone && screen === 'details' ? (
            <div className="details">
              <div className="chips">{MODS.map(([id, title]) => (
                <button type="button" key={id} className={id === detail ? 'on' : undefined} aria-pressed={id === detail}
                  onClick={() => setDetail(id)}>{title}</button>))}</div>
              <div className="one">{mods[detail]}</div>
            </div>
          ) : (
            <BrainStage layout={layout} result={result} frame={frame}
              phone={<Phone />} verdict={<Verdict result={result} frame={frame} />}
              caption={<CaptionBar result={result} frame={frame} />}
              showHero={!phone || screen === 'meet'} showBrain={!phone || screen === 'brain'} />
          )}
        </main>
        {mode === 'desk' && <aside className="rail right">{side('out')}</aside>}
        {mode === 'dock' && (
          <section className="dock">
            <div className="tabs" role="tablist">{MODS.map(([id, title]) => (
              <button type="button" role="tab" key={id} aria-selected={dock.includes(id)}
                onClick={() => setDock(dockPick(dock, id, SIDES))}>{title}</button>))}</div>
            <div className="panes">{mods[dock[0] as ModId]}{mods[dock[1] as ModId]}</div>
          </section>
        )}
        {phone && (
          <nav className="tabbar" role="tablist">{SCREENS.map(([id, icon, label]) => (
            <button type="button" role="tab" key={id} aria-selected={screen === id} onClick={() => setScreen(id)}>
              <i aria-hidden>{icon}</i>{label}</button>))}</nav>
        )}
      </div>
    </div>
  )
}
