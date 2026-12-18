// The dating page (become-the-female design; plan Task 5), design B "Messenger" (approved 2026-12-16, dark in every
// style): the left column is you on top, then the crowd as a conversation list; the chat in the middle, with the brain
// behind it, dim, brightening while his try replays; the right column is the science: his last try's spikes, his
// chance try by try, the chance of a yes at every mood and scent step, push against brake, the crowd by mood. Why not
// yet sits in the empty chat, under its stamp. Every rate is a cell of /api/dating/table; names, bios, taps and lines
// come from the routes. Chats are kept per male, keyed kind-seed, so a reply lands in its own chat.
import { useEffect, useRef, useState } from 'react'
import Brain3D from '../components/Brain3D'
import { PopButton } from '../components/PanelHelp'
import { Photos, type PhotoError } from '../components/dating/PhotoCard'
import Crowd from '../components/dating/Crowd'
import ChatDrawer, { type Chat } from '../components/dating/ChatDrawer'
import { BrainPanel, ChanceTrail, CrowdChart, PushBrake, WhereHeIs, useReplay, type Try } from '../components/dating/Science'
import { ProfileContext, TableContext, cellOf, keyOf, metersOf, situation } from '../components/dating/table'
import { HoverTip } from '../components/Tip'
import { FaceError, getDatingStatus, getDatingTable, postCrowd, postDatingBrain, postFace, postOpen, postReply,
  postRound } from '../api'
import type { Change, DatingStatus, DatingTable, EncounterResult, FaceScore, Her, Him, Layout, MaleOut, Profile,
  Turn } from '../types'

export const DATING_LABEL = 'Speed dating'
export const GRID_SCRIPT = 'scripts/app/run_dating_grid.py'
export const FACE_SCRIPT = 'scripts/app/fetch_face_models.py'

function tryOf(t: DatingTable, h: Him, her: Her, yes: boolean): Try {
  const c = cellOf(t, h.motivation, her)
  return { mood: h.motivation, step: her.step, chance: c.chance.value, lo: c.chance_range[0], hi: c.chance_range[1], yes }
}

function useDating() {
  const [status, setStatus] = useState<DatingStatus | null | 'down'>(null)
  const [table, setTable] = useState<DatingTable | null>(null)
  const [score, setScore] = useState<FaceScore | null>(null)
  const [scoring, setScoring] = useState(false)
  const [faceErr, setFaceErr] = useState<PhotoError | null>(null)
  const [her, setHer] = useState<Her | null>(null)
  const [males, setMales] = useState<Him[]>([])
  const [profiles, setProfiles] = useState<Record<string, Profile>>({})
  const [round, setRound] = useState(0)
  const [pending, setPending] = useState(false)
  const [sel, setSel] = useState<string | null>(null)
  const [chats, setChats] = useState<Record<string, Chat>>({})
  const [ended, setEnded] = useState<Set<string>>(new Set())
  const [trail, setTrail] = useState<Record<string, Try[]>>({})
  const [encs, setEncs] = useState<Record<string, EncounterResult | null>>({})
  const [brainBusy, setBrainBusy] = useState(false)
  const [engine, setEngine] = useState(true)   // false once the brain route says the engine is off: the brain hides
  const [unread, setUnread] = useState<Set<string>>(new Set())
  const selRef = useRef<string | null>(null)
  selRef.current = sel
  // each score starts a session; an answer from an older session is dropped (review 2026-12-17)
  const session = useRef(0)
  // one reply in flight at a time, across every chat: each reply carries her signals and returns new ones, so two at
  // once would undo one another's change (review 2026-12-17)
  const [replying, setReplying] = useState<string | null>(null)
  const replyingRef = useRef<string | null>(null)
  useEffect(() => {
    getDatingStatus().then((s) => {
      setStatus(s)
      if (s.grid) getDatingTable().then(setTable).catch(() => setStatus({ ...s, grid: false }))
    }).catch(() => setStatus('down'))
  }, [])
  const heard = (k: string) => { if (k !== selRef.current) setUnread((u) => new Set(u).add(k)) }
  const pick = (k: string) => { setSel(k); setUnread((u) => { const n = new Set(u); n.delete(k); return n }) }
  const known = (ps: Profile[], hs: Him[]) => setProfiles((p) => ({ ...p, ...Object.fromEntries(hs.map((h, i) => [keyOf(h), { name: ps[i].name, bio: ps[i].bio }])) }))
  const him = males.find((m) => keyOf(m) === sel) ?? null
  const last = him ? trail[keyOf(him)]?.at(-1) : undefined
  const m = him && her && table ? metersOf(table, him, her, last?.yes ?? false) : null
  const why = him && her && table && !him.matched ? cellOf(table, him.motivation, her).why_not : null
  const put = (h: Him) => setMales((ms) => ms.map((x) => (keyOf(x) === keyOf(h) ? h : x)))
  const addTry = (h: Him, herNow: Her, yes: boolean) => table &&
    setTrail((t) => ({ ...t, [keyOf(h)]: [...(t[keyOf(h)] ?? []), tryOf(table, h, herNow, yes)] }))
  const brain = async (h: Him, herNow: Her) => {
    const my = session.current
    setBrainBusy(true)
    const e = await postDatingBrain(h, herNow).catch(() => null)
    if (my !== session.current) { setBrainBusy(false); return }
    if (!e) setEngine(false)
    setEncs((x) => ({ ...x, [keyOf(h)]: e })); setBrainBusy(false)
  }
  const open = async (h: Him, herNow: Her) => {
    const k = keyOf(h), my = session.current
    setChats((c) => ({ ...c, [k]: { msgs: c[k]?.msgs ?? [], pending: true, suggestions: [] } }))
    const t = await postOpen(h, herNow).catch(() => null)
    if (my !== session.current) return
    setChats((c) => ({ ...c, [k]: { msgs: [...(c[k]?.msgs ?? []), ...(t ? [{ who: 'him' as const, text: t.line, feeling: t.feeling }] : [])],
      pending: false, suggestions: t?.suggestions ?? [] } }))
    if (t) heard(k)
    setEnded((e) => { const n = new Set(e); n.delete(k); return n })
  }
  const doScore = async (photos: File[], layer: 'women' | 'men') => {
    if (!table) return
    setScoring(true); setFaceErr(null)
    let s: FaceScore
    try { s = await postFace(photos, layer) } catch (e) {
      setFaceErr(e instanceof FaceError ? { reason: e.reason, photo: e.photo } : { reason: 'unreadable', photo: null })
      setScoring(false); return
    }
    const my = ++session.current
    setScore(s); setScoring(false)
    const h0: Her = { step: s.step, scent: 'off', taken: false }
    setHer(h0); setChats({}); setEnded(new Set()); setTrail({}); setEncs({}); setUnread(new Set())
    setPending(false); setReplying(null); replyingRef.current = null
    const crowd = (await postCrowd(s.step, Math.floor(Math.random() * 1e6))).males
    if (my !== session.current) return
    known(crowd, crowd.map((c) => c.him))
    setMales(crowd.map((c) => c.him)); setRound(1)
    setTrail(Object.fromEntries(crowd.map((c) => [keyOf(c.him), [tryOf(table, c.him, h0, c.yes)]])))
    const first = crowd.find((c) => c.him.matched)?.him ?? crowd[0].him
    setSel(keyOf(first)); selRef.current = keyOf(first)
    crowd.filter((c) => c.him.matched).forEach((c) => open(c.him, h0))
  }
  const doRound = async () => {
    if (!her || pending) return
    const my = session.current
    setPending(true)
    // a male whose reply is pending keeps his tap for that reply
    const busy = new Set(Object.entries(chats).filter(([, c]) => c.pending).map(([k]) => k))
    let out: MaleOut[] = []
    try { out = (await postRound(males.filter((x) => !busy.has(keyOf(x))), her)).males } catch { /* the round is lost, not the page */ }
    if (my !== session.current) return
    setPending(false); setRound((r) => r + 1)
    known(out, out.map((o) => o.him))
    out.forEach((o) => { put(o.him); addTry(o.him, her, o.yes) })
    out.filter((o) => o.him.matched).forEach((o) => open(o.him, her))
    const mine = out.find((o) => keyOf(o.him) === sel)
    if (mine && engine) brain(mine.him, her)
  }
  const send = async (text: string, change: Change | null) => {
    if (!him || !her) return
    const k = keyOf(him), my = session.current
    if (chats[k]?.pending || replyingRef.current) return
    replyingRef.current = k; setReplying(k)
    const done = () => { if (my === session.current) { replyingRef.current = null; setReplying(null) } }
    const history = (chats[k]?.msgs ?? []).filter((x) => x.who !== 'note').map((x) => ({ who: x.who, text: x.text, feeling: x.feeling ?? '' }))
    setChats((c) => ({ ...c, [k]: { ...(c[k] ?? { suggestions: [] }), msgs: [...(c[k]?.msgs ?? []), { who: 'her', text }], pending: true } }))
    let t: Turn
    try { t = await postReply(him, her, history, text, change) } catch {
      if (my !== session.current) return
      done()
      setChats((c) => ({ ...c, [k]: { ...(c[k] ?? { suggestions: [] }), msgs: [...(c[k]?.msgs ?? []), { who: 'note', text: 'not sent: try again' }], pending: false } }))
      return
    }
    if (my !== session.current) return
    done()
    setHer(t.her); put(t.him); addTry(t.him, t.her, !!t.yes)
    if (engine) brain(t.him, t.her)
    setChats((c) => ({ ...c, [k]: { msgs: [...(c[k]?.msgs ?? []), { who: 'him', text: t.line, feeling: t.feeling },
      ...(t.read?.source === 'none' ? [{ who: 'note' as const, text: 'read as neutral: no chat model set up' }] : []),
      ...(t.ended ? [{ who: 'note' as const, text: `${t.name} logged off` }] : [])],
    pending: false, suggestions: t.suggestions } }))
    heard(k)
    if (t.ended) setEnded((e) => new Set(e).add(k))
  }
  // his last try in the brain, fetched when you pick someone the brain hasn't shown yet
  useEffect(() => {
    if (engine && him && her && him.taps && !(keyOf(him) in encs) && !brainBusy) brain(him, her)
  }, [sel])   // eslint-disable-line react-hooks/exhaustive-deps
  return { status, table, score, scoring, faceErr, her, males, profiles, round, pending, replying, sel, setSel: pick, unread, chats,
    ended, him, m, why, trail, encs, brainBusy, engine, doScore, doRound, send }
}
type D = ReturnType<typeof useDating>

// the grid's four situations, as the chat sets them (table.situation)
const ON_YOU: [string, string][] = [['none', 'none'], ['low_male', 'a little'], ['full_male', 'a lot'], ['taken', 'taken']]

/** You, at the top of the left column: your three photos stay there to change at any time; under them, once scored,
 *  how your face rating sets your scent (the mark is where it started; your words move it), and the other males' scent
 *  on you, which only the chat changes (user 2026-12-16: one name, YOU; flat; each reading clear without a key). */
function You({ d }: { d: D }) {
  const s = d.score, her = d.her, hz = d.table?.female_hz ?? []
  return (
    <div className="dt-you">
      <div className="dt-k">YOU</div>
      <Photos onScore={d.doScore} busy={d.scoring || !d.table} again={!!s} error={d.faceErr} />
      {s && her && <div className="dt-you-now">
        <div className="dt-chain">
          <HoverTip className="dt-tip" tip={<>Your face scored higher than <b>{s.percentile}</b> of 100 rated faces.</>}>
            <div className="dt-face" tabIndex={0}><span className="lab">face rating</span><b className="dt-big">{s.percentile}%</b></div>
          </HoverTip>
          <span className="dt-arrow" aria-hidden>→</span>
          <HoverTip className="dt-tip" tip={<>Your face rating set where it started (the mark). What you say in the chat moves it.</>}>
            <div className="dt-scent" tabIndex={0}><span className="lab scent">your scent</span>
              <div className="dt-steps scent" aria-label={`your scent, step ${her.step} of ${hz.length}`}>{hz.map((_, i) => (
                <i key={i} className={`${i < her.step ? 'on' : ''}${i === s.step - 1 ? ' start' : ''}`} />))}</div></div>
          </HoverTip>
        </div>
        <div className="dt-onyou">
          <HoverTip className="dt-tip" tip={<>Other males&rsquo; scent on you lowers every male&rsquo;s chance. Only what you say in the chat changes it.</>}>
            <span className="lab" tabIndex={0}>other males on you</span>
          </HoverTip>
          <span className="dt-chips">{ON_YOU.map(([k, w]) => <span key={k} className={situation(her) === k ? 'on' : ''}>{w}</span>)}</span>
          <PopButton label="Details" title="You">
            <table className="setup"><tbody>
              <tr><th>Compared with</th><td>{s.n_ref} rated faces ({s.layer}), SCUT-FBP5500 test split</td></tr>
              <tr><th>Face model</th><td>CLIP ViT-B/32 + MEBeauty layer (CC BY-NC 4.0)</td></tr>
              <tr><th>Your scent</th><td>step {her.step} of {hz.length} (started at {s.step}): F cells {hz[her.step - 1]} Hz</td></tr>
              <tr><th>Male scent</th><td>{her.scent}</td></tr>
              <tr><th>Taken</th><td>{her.taken ? 'cVA plus low male scent (Laturney 2016)' : 'no'}</td></tr>
              <tr><th>Links</th><td>score to scent and words to scent are invented (scaffolds C18, C19)</td></tr>
            </tbody></table>
          </PopButton>
        </div>
      </div>}
    </div>
  )
}

function WhyNot({ d }: { d: D }) {
  if (!d.him || !d.why || !d.table) return null
  const w = d.table.why[d.why.reason]
  return (
    <div className="dt-plate">
      <div className="dt-k">WHY NOT YET</div>
      <div className="dt-line">{w.title}</div>
      <div className="dt-joke">“{w.jokes[d.him.seed % w.jokes.length]}”</div>
      <div className="dt-bars3">{([['now', d.why.chance, ''], ['warmer mood', d.why.chance_if.mood, 'mood'], ['stronger scent', d.why.chance_if.scent, 'scent']] as [string, number, string][]).map(([l, v, c]) => (
        <div key={l} className="dt-bar3"><span className={`tiny ${c}`}>{l}</span><span className="track"><i style={{ width: `${Math.min(100, 100 * v / 0.6)}%` }} /></span>
          <span className="tiny mono">{Math.round(100 * v)}%</span></div>))}</div>
    </div>
  )
}

/** Before scoring: what the page is, or which files are missing. */
function Setup({ d }: { d: D }) {
  const s = d.status
  return (
    <div className="dt-b-setup">
      <h2>Who wants to meet you?</h2>
      <p className="small muted">Add three photos on the left. Your score sets how strongly you come across to a crowd of
        simulated males, and each one decides for himself, on the saved runs of a real fly brain.</p>
      {s === 'down' && <p className="small no">The app server isn&rsquo;t running: start it with <code>scripts/app/serve.py</code>.</p>}
      {s && s !== 'down' && !s.grid && <p className="small no">The saved runs are missing: run <code>{GRID_SCRIPT}</code>.</p>}
      {s && s !== 'down' && !s.faces && <p className="small no">The face files are missing: run <code>{FACE_SCRIPT}</code>.</p>}
    </div>
  )
}

export default function Dating({ layout = null }: { layout?: Layout | null; hash?: string }) {
  const d = useDating()
  const k = d.him ? keyOf(d.him) : ''
  // only the try he just made: a replay still running for an earlier try is not shown as this one
  const enc = d.him && d.encs[k] && d.encs[k]!.seed === (d.him.seed + d.him.taps - 1) % (d.table?.seeds ?? 1) ? d.encs[k]! : null
  const [again, setAgain] = useState(0)
  const f = useReplay(enc, again)
  const started = !!d.score && !!d.table
  return (
    <TableContext.Provider value={d.table}>
      <ProfileContext.Provider value={d.profiles}>
        <div className="r10 dating dark">
          <div className="dt-shell">
            <header className="head">
              <span className="ask"><b>{DATING_LABEL}</b> · The profiles are made up, but the brain is real. Your score and
                the meaning given to your words are invented for fun.</span>
              <span className="state">{d.round ? <span>round <b>{d.round}</b></span> : null}</span>
            </header>
            <div className="dt-b">
              <aside className="dt-b-list">
                <You d={d} />
                {started && d.her && <Crowd males={d.males} selected={d.sel} onSelect={d.setSel} round={d.round} pending={d.pending}
                  onRound={d.doRound} ended={d.ended} chats={d.chats} her={d.her} unread={d.unread} />}
              </aside>
              <main className="dt-b-chat behind">
                {layout && d.engine && (
                  <div className={`dt-backbrain${d.brainBusy || (enc && f < enc.n_frames - 1) ? ' live' : ''}`}>
                    <Brain3D layout={layout} result={enc as EncounterResult} frame={f} transparent />
                  </div>)}
                {started ? <ChatDrawer him={d.him} chat={d.him ? d.chats[k] : undefined} onSend={d.send} ended={d.ended.has(k)}
                  waiting={d.replying !== null && d.replying !== k} />
                  : <Setup d={d} />}
                {started && d.him && !d.him.matched && <div className="dt-why-over"><WhyNot d={d} /></div>}
              </main>
              {started && <aside className="dt-b-sci">
                {d.him && d.engine && <BrainPanel layout={layout} enc={enc} frame={f} busy={d.brainBusy} compact
                  onReplay={() => setAgain((a) => a + 1)} />}
                <ChanceTrail trail={d.trail[k] ?? []} m={d.m} />
                <WhereHeIs him={d.him} her={d.her} trail={d.trail[k] ?? []} />
                <PushBrake m={d.m} />
                <CrowdChart males={d.males} her={d.her} selected={d.sel} onSelect={d.setSel} ended={d.ended} />
                {!d.him && <div className="dt-plate small muted">Pick someone to see his data.</div>}
              </aside>}
              {!started && <aside className="dt-b-sci" />}
            </div>
          </div>
        </div>
      </ProfileContext.Provider>
    </TableContext.Provider>
  )
}
