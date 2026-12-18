// The chat (design 3a): the selected male, his name and bio on top. Matched: his messages first, three suggested
// replies, the box and send; a MATCH stamp when it opens. Not matched: a NOT YET stamp over the chat and a greyed-out
// box (user 2026-12-16: no phone card). Ended: LOGGED OFF, the chat kept for a rematch. Name and bio from the routes.
import { useEffect, useRef, useState } from 'react'
import type { Change, Him, Suggestion } from '../../types'
import { useProfile } from './table'

export interface Msg { who: 'him' | 'her' | 'note'; text: string; feeling?: string }   // feeling: sent back, never shown
export interface Chat { msgs: Msg[]; pending: boolean; suggestions: Suggestion[] }

export default function ChatDrawer({ him, chat, onSend, ended, waiting = false }: {
  him: Him | null; chat: Chat | undefined; onSend: (text: string, change: Change | null) => void; ended: boolean
  waiting?: boolean   // another chat's reply is pending: send waits for it
}) {
  const [text, setText] = useState('')
  const [change, setChange] = useState<Change | null>(null)
  const end = useRef<HTMLDivElement>(null)
  const { name, bio } = useProfile(him ?? { kind: 'typical', seed: -1, motivation: 'typical', taps: 0, matched: false })
  useEffect(() => { setText(''); setChange(null) }, [him?.seed, him?.kind])
  useEffect(() => { end.current?.scrollIntoView?.({ block: 'end' }) }, [chat?.msgs.length, chat?.pending])
  if (!him) return <div className="dt-chat-bare"><div className="dt-ph-empty">Pick someone on the left.</div></div>
  const open = him.matched && !!chat
  const send = () => {
    if (!open || !text.trim() || chat?.pending || waiting) return
    onSend(text.trim(), change); setText(''); setChange(null)
  }
  const stamp = !him.matched ? (ended ? 'LOGGED OFF' : 'NOT YET') : (chat && chat.msgs.filter((m) => m.who === 'him').length <= 1 ? 'MATCH' : null)
  return (
    <div className={`dt-chat-bare${open ? '' : ' shut'}`}>
      <div className="dt-ph-top"><span><b>{name}</b><span className="dt-sub">{bio}</span></span></div>
      <div className="dt-msgs">
        {chat?.msgs.map((m, i) => <div key={i} className={`dt-msg ${m.who}`}>{m.text}</div>)}
        {chat?.pending && <div className="dt-msg him typing" aria-label={`${name} is typing`}><i /><i /><i /></div>}
        <div ref={end} />
      </div>
      {stamp && <span key={`${stamp}-${name}`} className={`dt-stamp ${stamp === 'MATCH' ? 'match' : 'not'}`} role="status">{stamp}</span>}
      <div className="dt-sugs">{open && chat.suggestions.map((s) => (
        <button type="button" key={s.text} className="dt-sug" onClick={() => { setText(s.text); setChange(s.change) }}>{s.text}</button>))}</div>
      <div className="dt-box">
        <input value={text} maxLength={500} disabled={!open} aria-label="your reply"
          placeholder={open ? 'Message' : 'You can write once he says yes'}
          onChange={(e) => { setText(e.target.value); setChange(null) }}
          onKeyDown={(e) => { if (e.key === 'Enter') send() }} />
        <button type="button" disabled={!open || !text.trim() || !!chat?.pending || waiting} onClick={send} aria-label="send">↑</button>
      </div>
    </div>
  )
}
