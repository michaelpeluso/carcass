// The crowd as a conversation list (design 2, 3a; design B, user 2026-12-16): matched males first with his last
// line, the rest "not yet". The heart at the right is pink for an unread message from him, grey otherwise (matched
// and read, or you can't reply yet; user 2026-12-16). Each icon carries two readings in the page's colours: the ring
// is his chance of a yes on his next try (green), the fill his mood, from the bottom up (blue); hovering the icon gives
// both numbers (user 2026-12-16). Chance from /api/dating/table; names from the routes.
import type { Her, Him } from '../../types'
import type { Chat } from './ChatDrawer'
import { MOOD, keyOf, metersOf, moodLevel, useProfile, useTable } from './table'
import { HoverTip } from '../Tip'

export interface CrowdProps {
  males: Him[]; selected: string | null; onSelect: (k: string) => void; round: number; pending: boolean
  onRound: () => void; ended: Set<string>; chats: Record<string, Chat>; her: Her; unread: Set<string>
}

/** Ring = chance of a yes on his next try (saved grid at his mood and your scent now); fill = his mood (0 flat .. 1
 *  keenest; mAL-silenced males carry the typical male's mood). */
export function ChanceAvatar({ him, her, size = 38 }: { him: Him; her: Her; size?: number }) {
  const c = metersOf(useTable(), him, her).chance.value
  const mood = moodLevel(him)
  const h = size / 2, r = h - 2.5, ri = r - 4, L = 2 * Math.PI * r
  const id = `clip-${keyOf(him)}`
  const tip = <span className="dt-avtip"><b className="chance">{Math.round(100 * c)}%</b><span>chance of a yes</span>
    <b className="mood">{Math.round(100 * mood)}%</b><span>mood: {MOOD[him.motivation]}</span></span>
  return (
    <HoverTip tip={tip} className="dt-tip">
      <svg className="dt-av" viewBox={`0 0 ${size} ${size}`} width={size} height={size}
        aria-label={`chance of a yes ${Math.round(100 * c)}%, mood ${Math.round(100 * mood)}%`}>
        <defs><clipPath id={id}><circle cx={h} cy={h} r={ri} /></clipPath></defs>
        <circle cx={h} cy={h} r={ri} className="well" />
        <rect x={0} width={size} y={h + ri - 2 * ri * mood} height={2 * ri * mood} clipPath={`url(#${id})`} className="mood" />
        <circle cx={h} cy={h} r={r} className="ring-bg" />
        <circle cx={h} cy={h} r={r} className="ring" strokeDasharray={`${c * L} ${L}`} transform={`rotate(-90 ${h} ${h})`} />
      </svg>
    </HoverTip>
  )
}

function Name({ him }: { him: Him }) {
  return <span className="nm">{useProfile(him).name}</span>
}

export default function Crowd({ males, selected, onSelect, round, pending, onRound, ended, chats, her, unread }: CrowdProps) {
  const order = [...males].sort((a, b) => Number(b.matched) - Number(a.matched))
  const all = males.every((m) => m.matched)
  return (
    <section className="dt-crowd list">
      <div className="dt-crowd-head">
        <b>{males.filter((m) => m.matched).length} of {males.length} want to meet you</b>
        <button type="button" className="btn dt-round sm" disabled={pending || all} onClick={onRound}
          title="everyone who hasn't said yes tries once more">{pending ? 'Waiting…' : `Next round${round ? ` (${round + 1})` : ''}`}</button>
      </div>
      <div className="dt-tiles">
        {order.map((m, i) => {
          const k = keyOf(m)
          const last = chats[k]?.msgs.filter((x) => x.who !== 'note').at(-1)
          return (
            <button type="button" key={k} style={{ animationDelay: `${round <= 1 ? i * 50 : 0}ms` }}
              className={`dt-tile${m.matched ? ' yes' : ''}${k === selected ? ' sel' : ''}`}
              aria-pressed={k === selected} onClick={() => onSelect(k)}>
              <ChanceAvatar him={m} her={her} />
              <Name him={m} />
              <span className="last">{m.matched ? (last ? `${last.who === 'her' ? 'you: ' : ''}${last.text}` : '…')
                : ended.has(k) ? 'logged off' : 'not yet'}</span>
              <span className={`hrt${unread.has(k) ? ' new' : ''}`} aria-label={unread.has(k) ? 'unread message' : undefined}>♥</span>
            </button>
          )
        })}
      </div>
    </section>
  )
}
