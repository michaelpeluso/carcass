// Your three photos (design 1, 7): three slots, the women/men layer, Score; one adults-only question after the first
// photo (localStorage), "no" removes it. Photos go only to the server on this PC, which holds them in memory; a face
// it refuses comes back as its reason and the photo's number.
import { useEffect, useRef, useState } from 'react'

export const ADULT_KEY = 'carcass.dating.adult'
export const FACE_ERRORS: Record<string, (n: number) => string> = {
  none: (n) => `No face found in photo ${n}. Try a clear photo of your face, looking at the camera.`,
  many: (n) => `More than one face in photo ${n}. Use a photo of just you (a face printed on clothing counts).`,
  small: (n) => `The face in photo ${n} is too small. Try a closer photo.`,
  unreadable: (n) => `Can't read photo ${n}. Try a JPG or PNG.`,
  large: (n) => `Photo ${n} is over 20 MB. Try a smaller copy.`,
}
export interface PhotoError { reason: string; photo: number | null }

export function Photos({ onScore, busy, again = false, error = null }: { onScore: (photos: File[], layer: 'women' | 'men') => void
  busy: boolean; again?: boolean; error?: PhotoError | null }) {
  const [urls, setUrls] = useState<(string | null)[]>([null, null, null])
  const [files, setFiles] = useState<(File | null)[]>([null, null, null])
  const [layer, setLayer] = useState<'women' | 'men'>('women')
  const [ask, setAsk] = useState<number | null>(null)
  const live = useRef(urls)
  live.current = urls
  useEffect(() => () => live.current.forEach((u) => u && URL.revokeObjectURL(u)), [])   // on leaving the page
  const put = (i: number, f: File | undefined) => {
    if (!f) return
    if (urls[i]) URL.revokeObjectURL(urls[i] as string)
    setUrls((u) => u.map((x, j) => (j === i ? URL.createObjectURL(f) : x)))
    setFiles((fs) => fs.map((x, j) => (j === i ? f : x)))
    if (localStorage.getItem(ADULT_KEY) !== 'yes') setAsk(i)
  }
  const answer = (yes: boolean) => {
    if (yes) localStorage.setItem(ADULT_KEY, 'yes')
    else {
      setUrls((u) => u.map((x, j) => (j === ask ? null : x)))
      setFiles((fs) => fs.map((x, j) => (j === ask ? null : x)))
    }
    setAsk(null)
  }
  return (
    <div className="dt-photos">
      <div className="dt-slots">
        {urls.map((u, i) => (
          <label key={i} className={`dt-slot${u ? ' has' : ''}`} title={u ? 'change this photo' : 'add a photo'}>
            {u ? <img src={u} alt={`photo ${i + 1}`} /> : <span>+</span>}
            <input type="file" accept="image/*" hidden onChange={(e) => put(i, e.target.files?.[0])} />
          </label>
        ))}
      </div>
      <div className="dt-row">
        <div className="seg" role="radiogroup" aria-label="rate my face as">
          {(['women', 'men'] as const).map((l) => (
            <button key={l} type="button" className={layer === l ? 'on' : ''} aria-pressed={layer === l}
              onClick={() => setLayer(l)}>{l === 'women' ? 'Woman' : 'Man'}</button>))}
        </div>
        <button type="button" className="btn dt-go" disabled={!urls.every(Boolean) || busy} onClick={() => onScore(files as File[], layer)}>
          {busy ? 'Scoring…' : again ? 'Score again' : 'Score'}</button>
      </div>
      {error && <div className="small no dt-err" role="alert">{(FACE_ERRORS[error.reason] ?? FACE_ERRORS.unreadable)((error.photo ?? 0) + 1)}</div>}
      {ask !== null && (
        <div className="dt-modal" role="dialog" aria-label="adults only">
          <div className="dt-modal-box">
            <b>This page is for adults.</b>
            <p className="small">His messages can be rude. Are you 18 or over?</p>
            <div className="dt-row"><button type="button" className="btn" onClick={() => answer(true)}>Yes</button>
              <button type="button" className="btn ghost" onClick={() => answer(false)}>No, remove the photo</button></div>
          </div>
        </div>
      )}
    </div>
  )
}
