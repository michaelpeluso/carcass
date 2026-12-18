import type { ChatLine, Change, Cues, DatingStatus, DatingTable, EncounterResult, FaceScore, Her, Him, Knobs, Layout,
  LedgerRow, Literature, MaleOut, MaleState, MindPayload, Neuron, QuickRate, Reachability, RunManifest, SavedRow, Status,
  Turn } from './types'

async function get<T>(path: string): Promise<T> {
  const r = await fetch(`/api/${path}`)
  if (!r.ok) throw new Error(`${path}: ${r.status} ${await r.text()}`)
  return r.json() as Promise<T>
}

async function post<T>(path: string, body: unknown): Promise<T> {
  const r = await fetch(`/api/${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!r.ok) throw new Error(`${path}: ${r.status} ${await r.text()}`)
  return r.json() as Promise<T>
}

export interface RunRequest {
  state: MaleState
  cues: Cues
  seed: number
}

export const getStatus = () => get<Status>('status')
export const getLayout = () => get<Layout>('layout')
export const getSaved = () => get<SavedRow[]>('saved')
export const getKnobs = () => get<Knobs>('knobs')
export const getLedger = () => get<LedgerRow[]>('ledger')
export const getLiterature = () => get<Record<string, Literature>>('literature')
export const getNeuron = (idx: number) => get<Neuron>(`neuron/${idx}`)
export const getManifest = (name: string) => get<RunManifest>(`manifest/${encodeURIComponent(name)}`)
export const getMind = () => get<MindPayload>('mind')
export const getReachability = () => get<Reachability>('reachability')
export const getSummaries = () => get<Record<string, string>>('summary')
export const postEncounter = (req: RunRequest) => post<EncounterResult>('encounter', req)
export const postQuickRate = (req: RunRequest) => post<QuickRate>('quickrate', req)

// ---- the dating page (plan Task 5): photos stay on this PC, sent only to the local server and held in memory there
/** A face the scorer refused: its reason (none, many, small, unreadable) and which photo (0-2), when known. */
export class FaceError extends Error {
  reason: string
  photo: number | null
  constructor(reason: string, photo: number | null) { super(`face: ${reason}`); this.reason = reason; this.photo = photo }
}
const base64 = (f: File) => new Promise<string>((ok, fail) => {
  const r = new FileReader()
  r.onload = () => ok(String(r.result).split(',')[1] ?? '')
  r.onerror = () => fail(r.error)
  r.readAsDataURL(f)
})
export async function postFace(photos: File[], layer: 'women' | 'men'): Promise<FaceScore> {
  const r = await fetch('/api/dating/score', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ layer, photos: await Promise.all(photos.map(base64)) }) })
  if (r.ok) return r.json() as Promise<FaceScore>
  const detail = await r.json().then((b) => b?.detail).catch(() => null)
  if (detail && typeof detail === 'object' && 'reason' in detail) throw new FaceError(detail.reason, detail.photo ?? null)
  throw new FaceError(r.status === 413 ? 'large' : 'unreadable', null)
}
export const getDatingStatus = () => get<DatingStatus>('dating/status')
export const getDatingTable = () => get<DatingTable>('dating/table')
export const postCrowd = (step: number, draw: number) => post<{ males: MaleOut[] }>('dating/crowd', { step, draw })
export const postRound = (males: Him[], her: Her) => post<{ males: MaleOut[] }>('dating/round', { males, her })
export const postOpen = (him: Him, her: Her) => post<Turn>('dating/open', { him, her })
export const postReply = (him: Him, her: Her, history: ChatLine[], reply: string, change: Change | null) =>
  post<Turn>('dating/reply', { him, her, history, reply, change })
export const postDatingBrain = (him: Him, her: Her) => post<EncounterResult>('dating/brain', { him, her })
