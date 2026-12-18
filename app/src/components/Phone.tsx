// The dating-app side (DEC-047 dashboard): a swipe-style dating app, laid out the way such apps are so anyone reads it
// at a glance (2026-11-29), with Carcass's own name, mark, colours and icons (DEC-050). One of the study's four
// named profiles fills the card; ↺ and → change who he meets, ✕ and ♥ are the visitor's guess (it blinks), the Meet
// button under the phone runs one live meeting, and the fly's own choice then glows steadily on ✕ or ♥ (round 11).
// The star and the tab bar are shown but do nothing. The fly swipes right (LIKE, a match) when his song command
// neurons fired in this run and left (NOPE) when they did not; the result comes from the server's readout, never
// from the front end. Names, bios and photos are fiction (the photos are AI-generated illustrations, round
// 12); each profile's cue set is the study's (ledger profiles.*), and the phone's one "?" says so.
import { useEffect, useState, type ReactNode } from 'react'
import { CUE_SHORT, NAMED, PROFILE_ORDER, profileFor } from '../profiles'
import { sameCues, topLevels, useApp } from '../store'
import DrawnFly from './DrawnFly'
import PanelHelp from './PanelHelp'

export type Swipe = 'match' | 'pass' | null

/** Match once the song neurons have fired in the playback; pass once a silent run has played out. */
export function swipeOf(yes: number | null | undefined, frame: number, songFrame: number | null, lastFrame: number,
  running: boolean): Swipe {
  if (running || yes === null || yes === undefined) return null
  if (yes === 1) return songFrame === null || frame >= songFrame ? 'match' : null
  return frame >= lastFrame ? 'pass' : null
}

/** The status-bar clock, as phones show it: hour without a leading zero, no AM/PM. */
export function formatClock(d: Date): string {
  return `${d.getHours() % 12 || 12}:${String(d.getMinutes()).padStart(2, '0')}`
}

function useClock(): string {
  const [now, setNow] = useState(() => new Date())
  useEffect(() => {
    const t = setInterval(() => setNow(new Date()), 20000)
    return () => clearInterval(t)
  }, [])
  return formatClock(now)
}

// Our own line icons (24 x 24, stroke = currentColor).
const ICON: Record<string, ReactNode> = {
  rewind: <><path d="M4.5 12a7.5 7.5 0 1 0 2.2-5.3" /><path d="M4 4.5v4h4" /></>,
  nope: <><path d="M6 6l12 12" /><path d="M18 6L6 18" /></>,
  star: <path d="M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8-4.3-4.1 5.9-.8z" />,
  like: <path d="M12 20s-7.5-4.6-7.5-10A4.3 4.3 0 0 1 12 7.3 4.3 4.3 0 0 1 19.5 10c0 5.4-7.5 10-7.5 10z" />,
  next: <><path d="M5 12h13" /><path d="M13 6.5l5.5 5.5-5.5 5.5" /></>,
  deck: <><rect x="6" y="4" width="12" height="16" rx="2.5" /><path d="M3.5 7v10M20.5 7v10" /></>,
  explore: <><rect x="4" y="4" width="7" height="7" rx="1.5" /><rect x="13" y="4" width="7" height="7" rx="1.5" />
    <rect x="4" y="13" width="7" height="7" rx="1.5" /><rect x="13" y="13" width="7" height="7" rx="1.5" /></>,
  likes: <><circle cx="12" cy="12" r="8" /><path d="M12 8l1.3 2.7 2.9.4-2.1 2 .5 2.9L12 14.6 9.4 16l.5-2.9-2.1-2 2.9-.4z" /></>,
  chat: <path d="M4.5 6.5A2.5 2.5 0 0 1 7 4h10a2.5 2.5 0 0 1 2.5 2.5v7A2.5 2.5 0 0 1 17 16h-6.5L6 19.5V16H7a2.5 2.5 0 0 1-2.5-2.5z" />,
  profile: <><circle cx="12" cy="8.5" r="3.5" /><path d="M5 20c.8-3.6 3.6-5.5 7-5.5s6.2 1.9 7 5.5" /></>,
  bell: <><path d="M6.5 16V11a5.5 5.5 0 0 1 11 0v5l1.5 2h-14z" /><path d="M10 20.5a2 2 0 0 0 4 0" /></>,
  sliders: <><path d="M5 7h14M5 17h14" /><circle cx="9" cy="7" r="2" /><circle cx="15" cy="17" r="2" /></>,
}

function Icon({ name, size = 22, fill = false }: { name: string; size?: number; fill?: boolean }) {
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} aria-hidden fill={fill ? 'currentColor' : 'none'}
      stroke="currentColor" strokeWidth={fill ? 0 : 2} strokeLinecap="round" strokeLinejoin="round">{ICON[name]}</svg>
  )
}

/** Carcass's mark: a small fly seen from above (our own drawing). */
function Mark() {
  return (
    <svg viewBox="0 0 24 24" width={18} height={18} aria-hidden>
      <defs><linearGradient id="ph-mark" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stopColor="var(--ph-brand-a)" /><stop offset="1" stopColor="var(--ph-brand-b)" /></linearGradient></defs>
      <g fill="url(#ph-mark)">
        <ellipse cx="7.5" cy="10" rx="5" ry="3" transform="rotate(-30 7.5 10)" opacity="0.75" />
        <ellipse cx="16.5" cy="10" rx="5" ry="3" transform="rotate(30 16.5 10)" opacity="0.75" />
        <ellipse cx="12" cy="14.5" rx="3.2" ry="6" /><circle cx="12" cy="6.5" r="2.6" />
      </g>
    </svg>
  )
}


/** Who he meets (round 14): under the phone, above Meet, a short select and the current fly's one-line summary,
 *  kept at one fixed height so switching flies never moves anything. */
export function WhoPicker() {
  const { cues, setCues, knobs, setGuess } = useApp()
  const current = profileFor(cues)
  const named = NAMED.find((p) => p.key === current.key)
  const choose = (key: string) => {
    const p = NAMED.find((x) => x.key === key)
    if (p && knobs) { setCues(topLevels(knobs, p.cues)); setGuess(null) }
  }
  return (
    <div className="who-pick">
      <div className="who-head"><span className="tiny muted">Who he meets</span><PanelHelp panel="phone" /></div>
      <select value={named ? named.key : ''} onChange={(e) => choose(e.target.value)} aria-label="choose who he meets">
        {!named && <option value="">{current.name}</option>}
        {NAMED.map((p) => <option key={p.key} value={p.key}>{p.name}</option>)}
      </select>
      <div className="tiny who-sum">{named ? named.blurb : current.bio}</div>
    </div>
  )
}

export default function Phone() {
  const { cues, setCues, knobs, meet, result: last, running, engine, frame, guess, setGuess, ranCues } = useApp()
  // a decision belongs to the fly it was made for: switching fly straightens the card (round 13)
  const result = last && sameCues(ranCues, cues) ? last : null
  const clock = useClock()
  const current = profileFor(cues)
  const [broken, setBroken] = useState(false)
  useEffect(() => { setBroken(false) }, [current.key])
  const src = !broken && current.photos.length ? current.photos[0] : null
  const at = PROFILE_ORDER.findIndex((k) => k === current.key)
  const go = (step: number) => {
    if (!knobs) return
    const next = NAMED.find((p) => p.key === PROFILE_ORDER[((at < 0 ? 0 : at) + step + PROFILE_ORDER.length) % PROFILE_ORDER.length])
    if (next) { setCues(topLevels(knobs, next.cues)); setGuess(null) }
  }
  const pick = (g: 'like' | 'nope') => setGuess(guess === g ? null : g)
  const songFrame = result && result.song_onset_ms !== null
    ? result.pre_frames + Math.round(result.song_onset_ms / result.frame_ms) : null
  const swipe = swipeOf(result?.yes, frame, songFrame, (result?.n_frames ?? 1) - 1, running)
  const ready = engine === 'ready'
  const chose = swipe === 'match' ? 'like' : swipe === 'pass' ? 'nope' : null
  const cls = (g: 'like' | 'nope') => `${chose === g ? ' chosen' : ''}${guess === g && !chose ? ' guessed' : ''}`
  return (
    <div className="phone-side panel" id="phone">
      <div className="phone">
        <div className="ph">
          <div className="ph-status"><span className="ph-clock">{clock}</span><span className="ph-batt" aria-hidden /></div>
          <div className="ph-bar">
            <span className="ph-brand"><Mark />carcass</span>
            <span className="ph-bar-icons" aria-hidden><Icon name="bell" size={18} /><Icon name="sliders" size={18} /></span>
          </div>
          <div className="ph-deck">
            <div className="ph-card ph-back" aria-hidden />
            <div className={`ph-card${swipe ? ` swiped-${swipe}` : ''}`}>
              {src ? <img className="ph-img" src={src} alt={`${current.name}'s profile photo (AI-generated illustration)`}
                onError={() => setBroken(true)} draggable={false} />
                : <div className="ph-photo"><DrawnFly size={150} /></div>}
              <div className="ph-tap" onClick={() => go(1)} role="button" aria-label="skip to the next fly" />
              {swipe === 'match' && <span className="ph-stamp like">LIKE</span>}
              {swipe === 'pass' && <span className="ph-stamp nope">NOPE</span>}
              <div className="ph-info">
                <div className="ph-who"><b className="ph-name">{current.name}</b> <span className="ph-age">{current.age}</span></div>
                <div className="ph-bio">{current.bio}</div>
                <div className="ph-tags">{Object.keys(cues).map((c) => <span key={c}>{CUE_SHORT[c] ?? c}</span>)}</div>
              </div>
            </div>
            <div className={`ph-match ${swipe ?? 'wait'}`} role="status">
              {swipe === 'match' && <><b>It's a match!</b> He sang {result?.song_onset_ms} ms after touching her.</>}
              {swipe === 'pass' && <>No song this time, so he swiped left.</>}
              {chose && guess && <span className={`ph-verdict ${guess === chose ? 'right' : 'wrong'}`}>
                {guess === chose ? 'You guessed right' : 'You guessed wrong'}</span>}
              {result?.already_singing && !running && <>He was already singing before he touched her (not scored).</>}
            </div>
          </div>
          <div className="ph-btns">
            <button type="button" className="ph-act sm rewind" aria-label="previous profile"
              onClick={() => go(-1)}><Icon name="rewind" size={18} /></button>
            <button type="button" className={`ph-act lg nope${cls('nope')}`}
              aria-pressed={guess === 'nope'} aria-label="guess: he will not court her" onClick={() => pick('nope')}>
              <Icon name="nope" size={24} /></button>
            <button type="button" className="ph-act sm star" disabled
              aria-label="super like (not in this demo)"><Icon name="star" size={18} fill /></button>
            <button type="button" className={`ph-act lg like${cls('like')}`}
              aria-pressed={guess === 'like'} aria-label="guess: he will court her" onClick={() => pick('like')}>
              <Icon name="like" size={24} fill /></button>
            <button type="button" className="ph-act sm skip" aria-label="next profile"
              onClick={() => go(1)}><Icon name="next" size={18} /></button>
          </div>
        </div>
      </div>
      <WhoPicker />
      <button type="button" className={`meet-btn${running ? ' busy' : ''}`} disabled={!ready || running}
        onClick={() => meet()} aria-label={running ? 'Meeting…' : 'Meet: run one live meeting'}>{running ? 'Meeting…' : 'Meet'}</button>
      <div className="tiny muted meet-hint">{guess ? `Your guess: he will${guess === 'like' ? '' : ' not'} court her`
        : 'Guess with ✕ or ♥ first (optional)'}</div>
      <div className="small muted phone-note">Profiles and photos are made up (AI-generated); their cues are the study's.</div>
    </div>
  )
}
