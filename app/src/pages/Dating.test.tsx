// The dating page (plan Task 5, design B, revised 2026-12-16) against a fake server: fetch is stubbed, every rate
// comes from the table route, names and bios from the males the routes return.
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import Dating from './Dating'
import { DEV_WORDING } from './devWording.testutil'

const KINDS = ['highest', 'typical', 'middling', 'low', 'lowest', 'mal_silenced'] as const
const SITS = ['none', 'low_male', 'full_male', 'taken'] as const
const CROWD: [string, number][] = [['highest', 5], ['typical', 10], ['middling', 4], ['low', 2], ['lowest', 1], ['mal_silenced', 2]]
const NAMES = ['Aaron', 'Ben', 'Cal', 'Dev', 'Eli', 'Finn', 'Gus', 'Hal', 'Ivo', 'Jay', 'Kit', 'Lev', 'Mo', 'Ned', 'Oz', 'Pip',
  'Quin', 'Rex', 'Sol', 'Tom', 'Ugo', 'Vic', 'Wes', 'Xan']
const HZ = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
const rung = (k: string) => (k === 'mal_silenced' ? 1 : KINDS.indexOf(k as never))
const chanceAt = (k: string, s: string, step: number) => +(0.1 + 0.03 * step - 0.05 * rung(k) - (s === 'none' ? 0 : 0.04) + (k === 'mal_silenced' ? 0.5 : 0)).toFixed(2)

function table() {
  const cells: Record<string, unknown> = {}
  for (const k of KINDS) for (const s of SITS) for (let step = 1; step <= 10; step++) {
    const c = chanceAt(k, s, step)
    cells[`${k}|${s}|${step}`] = { push: { value: 600 + 10 * step, scaled: 10 * step }, brake: { value: 350 + 20 * rung(k), scaled: 20 * rung(k) },
      arousal: { value: 40, scaled: 50 }, chance: { value: c, scaled: Math.round(100 * c) }, chance_range: [c - 0.05, c + 0.05],
      why_not: { reason: 'mood', chance: c, chance_if: { mood: c + 0.1, scent: c + 0.05 } } }
  }
  return { cells, female_hz: HZ, seeds: 128, levels: Object.fromEntries(KINDS.map((k) => [k, [`setting ${k}`, 'No fly measured']])),
    fly: Object.fromEntries(KINDS.map((k) => [k, null])),
    why: { mood: { title: 'Not in the mood', jokes: ['couch mood'] }, scent: { title: "Hasn't noticed you yet", jokes: ['who'] },
      luck: { title: 'Bad luck so far', jokes: ['dice'] } } }
}

type Him = { kind: string; seed: number; motivation: string; taps: number; matched: boolean }
type Her = { step: number; scent: string; taken: boolean }
const males = (): Him[] => CROWD.flatMap(([k, n]) => Array(n).fill(k)).map((k, i) => ({ kind: k, seed: i, motivation: k, taps: 1, matched: i % 3 === 0 }))
const out = (h: Him, her: Her) => ({ him: h, yes: h.matched, name: NAMES[h.seed], bio: `bio of ${NAMES[h.seed]}`,
  ...(h.matched ? {} : { why_not: { reason: 'mood', chance: chanceAt(h.motivation, 'none', her.step), chance_if: { mood: 0.5, scent: 0.4 } } }) })
const turn = (h: Him, her: Her, line: string, extra = {}) => ({ him: h, her, yes: true, ended: false, name: NAMES[h.seed], bio: `bio of ${NAMES[h.seed]}`,
  line, feeling: 'keen', suggestions: [{ text: 'tell me more', change: { female: 1, scent: 'off', taken: false, warmth: 1 } }],
  read: { source: 'suggestion' }, meters: {}, ...extra })

// the fake server: each route answers at once unless the test holds it
let status = { grid: true, faces: true, llm: false }
let scoreError: { reason: string; photo: number } | null = null
let calls: { url: string; body: Record<string, unknown> }[] = []
let held: Record<string, ((v?: unknown) => void)[]> = {}
let replyFor: (b: Record<string, unknown>) => unknown = (b) => turn({ ...(b.him as Him), taps: (b.him as Him).taps + 1 }, b.her as Her, `re: ${b.reply}`)
let brainFor: (b: Record<string, unknown>) => unknown = () => null
const hold = (route: string) => { held[route] = held[route] ?? [] }
const release = async (route: string) => { await act(async () => { held[route].shift()?.() }) }
const reply = (body: unknown, ok = true, code = 200) => ({ ok, status: code, json: async () => body, text: async () => JSON.stringify(body) })

beforeEach(() => {
  status = { grid: true, faces: true, llm: false }; scoreError = null; calls = []; held = {}
  replyFor = (b) => turn({ ...(b.him as Him), taps: (b.him as Him).taps + 1 }, b.her as Her, `re: ${b.reply}`)
  brainFor = () => null
  localStorage.clear()
  vi.stubGlobal('URL', Object.assign(URL, { createObjectURL: () => 'blob:x', revokeObjectURL: () => {} }))
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: { body?: string }) => {
    const body = init?.body ? JSON.parse(init.body) : {}
    calls.push({ url, body })
    const route = url.replace('/api/dating/', '')
    if (held[route]) await new Promise((r) => held[route].push(r))
    switch (route) {
      case 'status': return reply(status)
      case 'table': return status.grid ? reply(table()) : reply({ detail: 'no grid (run scripts/app/run_dating_grid.py)' }, false, 503)
      case 'score': return scoreError ? reply({ detail: scoreError }, false, 422) : reply({ percentile: 72, step: 8, n_ref: 205, layer: body.layer })
      case 'crowd': return reply({ males: males().map((h) => out(h, { step: body.step, scent: 'off', taken: false })) })
      case 'round': return reply({ males: (body.males as Him[]).filter((h) => !h.matched).map((h) => out({ ...h, taps: h.taps + 1, matched: true }, body.her)) })
      case 'open': return reply(turn(body.him, body.her, `hi from ${NAMES[(body.him as Him).seed]}`))
      case 'reply': return reply(replyFor(body))
      case 'brain': { const e = brainFor(body); return e ? reply(e) : reply({ detail: 'engine off' }, false, 503) }
      default: return reply(null, false, 404)
    }
  }))
})
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

const photo = () => new File(['x'], 'me.png', { type: 'image/png' })
const slots = () => [...document.querySelectorAll<HTMLInputElement>('.dt-slot input')]
async function addPhotos(n = 3) {
  for (const input of slots().slice(0, n)) await act(async () => { fireEvent.change(input, { target: { files: [photo()] } }) })
}
async function start() {
  localStorage.setItem('carcass.dating.adult', 'yes')
  render(<Dating />)
  await addPhotos()
  fireEvent.click(await screen.findByRole('button', { name: 'Score' }))
  await screen.findByText(/of 24 want to meet you/)
}
const tile = (name: string) => screen.getByText(name, { selector: '.nm' }).closest('button')!
const box = () => screen.getByLabelText('your reply') as HTMLInputElement
const send = () => screen.getByRole('button', { name: 'send' })
const chat = () => document.querySelector('.dt-msgs')!.textContent ?? ''

// --- you ---------------------------------------------------------------------------------------------------------------
test('YOU shows the face rating as one big number, and its details give the comparison and your scent', async () => {
  await start()
  const you = document.querySelector('.dt-you-now')!
  expect(you.querySelector('.dt-big')!.textContent).toBe('72%')
  expect(you.querySelector('.dt-face')!.textContent!.match(/\d+/g)).toEqual(['72'])
  fireEvent.click(screen.getByRole('button', { name: /Details/ }))
  const pop = await screen.findByRole('dialog', { name: 'You' })
  expect(pop.textContent).toMatch(/205 rated faces \(women\)/)
  expect(pop.textContent).toMatch(/step 8 of 10/)
  expect(pop.textContent).toMatch(/80 Hz/)
})

test('the photos go to the server once, as three images with the chosen layer', async () => {
  await start()
  const score = calls.filter((c) => c.url === '/api/dating/score')
  expect(score).toHaveLength(1)
  expect(score[0].body.layer).toBe('women')
  expect(score[0].body.photos).toHaveLength(3)
})

test('the adult question comes once, after the first photo; "no" discards that photo', async () => {
  render(<Dating />)
  await addPhotos(1)
  fireEvent.click(await screen.findByRole('button', { name: /No, remove the photo/ }))
  expect(document.querySelectorAll('.dt-slot img')).toHaveLength(0)
  await addPhotos(1)
  fireEvent.click(await screen.findByRole('button', { name: 'Yes' }))
  expect(localStorage.getItem('carcass.dating.adult')).toBe('yes')
  await addPhotos(3)
  expect(screen.queryByRole('dialog', { name: 'adults only' })).toBeNull()
  expect(document.querySelectorAll('.dt-slot img')).toHaveLength(3)
})

test.each([['none', /No face found in photo 2/], ['many', /face printed on clothing counts/], ['small', /too small/],
  ['unreadable', /Can't read photo 2/]])('the face error "%s" has its own message', async (reason, message) => {
  scoreError = { reason, photo: 1 }
  localStorage.setItem('carcass.dating.adult', 'yes')
  render(<Dating />)
  await addPhotos()
  fireEvent.click(await screen.findByRole('button', { name: 'Score' }))
  expect(await screen.findByText(message)).toBeTruthy()
})

// --- the crowd ---------------------------------------------------------------------------------------------------------
test('24 males, matched first, under "N of 24 want to meet you", with names and bios from the server', async () => {
  await start()
  expect(screen.getByText('8 of 24 want to meet you')).toBeTruthy()
  const names = [...document.querySelectorAll('.dt-tile .nm')].map((e) => e.textContent)
  expect(names).toHaveLength(24)
  expect(names.slice(0, 8)).toEqual(NAMES.filter((_, i) => i % 3 === 0))
  expect(screen.getByText('bio of Aaron')).toBeTruthy()   // the first match is open
})

test('the list icon hover gives his chance from the table and his mood', async () => {
  await start()
  fireEvent.mouseMove(tile('Ben').querySelector('svg.dt-av')!, { clientX: 5, clientY: 5 })
  const tip = await screen.findByRole('tooltip')
  expect(tip.textContent).toContain(`${Math.round(100 * chanceAt('highest', 'none', 8))}%`)   // Ben: seed 1, highest
  expect(tip.textContent).toMatch(/mood: very eager/)
})

test('a male not matched shows NOT YET, a disabled box and why not yet', async () => {
  await start()
  fireEvent.click(tile('Ben'))
  expect(screen.getByRole('status').textContent).toBe('NOT YET')
  expect(box().disabled).toBe(true)
  expect(screen.getByText('Not in the mood')).toBeTruthy()
})

test('a match opens with his message first and MATCH', async () => {
  await start()
  await waitFor(() => expect(chat()).toContain('hi from Aaron'))
  expect(document.querySelector('.dt-msg')!.classList.contains('him')).toBe(true)
  expect(screen.getByRole('status').textContent).toBe('MATCH')
})

test('Next round sends only males not matched, can\'t fire twice, and leaves out a male whose reply is pending', async () => {
  await start()
  await waitFor(() => expect(chat()).toContain('hi from Aaron'))
  hold('reply')
  fireEvent.change(box(), { target: { value: 'hey' } })
  fireEvent.click(send())
  hold('round')
  const next = screen.getByRole('button', { name: /Next round/ })
  fireEvent.click(next)
  await waitFor(() => expect((screen.getByRole('button', { name: /Waiting|Next round/ }) as HTMLButtonElement).disabled).toBe(true))
  fireEvent.click(screen.getByRole('button', { name: /Waiting|Next round/ }))
  await waitFor(() => expect(calls.filter((c) => c.url.endsWith('/round'))).toHaveLength(1))
  const sent = calls.find((c) => c.url.endsWith('/round'))!.body.males as Him[]
  expect(sent.some((h) => h.seed === 0)).toBe(false)
  await release('round')
  await waitFor(() => expect(screen.getByText('24 of 24 want to meet you')).toBeTruthy())
  await release('reply')
})

// --- the chat ----------------------------------------------------------------------------------------------------------
test('a suggestion fills the box; editing it drops its change', async () => {
  await start()
  fireEvent.click(await screen.findByRole('button', { name: 'tell me more' }))
  expect(box().value).toBe('tell me more')
  fireEvent.click(send())
  await waitFor(() => expect(chat()).toContain('re: tell me more'))
  expect(calls.filter((c) => c.url.endsWith('/reply')).at(-1)!.body.change).toEqual({ female: 1, scent: 'off', taken: false, warmth: 1 })
  fireEvent.click(await screen.findByRole('button', { name: 'tell me more' }))
  fireEvent.change(box(), { target: { value: 'tell me more, now' } })
  fireEvent.click(send())
  await waitFor(() => expect(chat()).toContain('re: tell me more, now'))
  expect(calls.filter((c) => c.url.endsWith('/reply')).at(-1)!.body.change).toBeNull()
})

test('send is disabled while a reply is pending, and a reply after switching lands in the first chat', async () => {
  await start()
  await waitFor(() => expect(chat()).toContain('hi from Aaron'))
  hold('reply')
  fireEvent.change(box(), { target: { value: 'hey you' } })
  fireEvent.click(send())
  fireEvent.change(box(), { target: { value: 'again' } })
  expect((send() as HTMLButtonElement).disabled).toBe(true)
  fireEvent.click(tile('Dev'))
  await waitFor(() => expect(chat()).toContain('hi from Dev'))
  await release('reply')
  expect(chat()).not.toContain('re: hey you')
  expect(tile('Aaron').querySelector('.hrt.new')).toBeTruthy()   // an unread reply lights his heart
  fireEvent.click(tile('Aaron'))
  expect(chat()).toContain('re: hey you')
  expect(calls.filter((c) => c.url.endsWith('/reply'))).toHaveLength(1)
})

test('while one reply is pending, send waits in every chat, so her signals never cross', async () => {
  await start()
  await waitFor(() => expect(chat()).toContain('hi from Aaron'))
  hold('reply')
  fireEvent.change(box(), { target: { value: 'hey you' } })
  fireEvent.click(send())
  fireEvent.click(tile('Dev'))
  await waitFor(() => expect(chat()).toContain('hi from Dev'))
  fireEvent.change(box(), { target: { value: 'hi dev' } })
  expect((send() as HTMLButtonElement).disabled).toBe(true)
  fireEvent.click(send())
  expect(calls.filter((c) => c.url.endsWith('/reply'))).toHaveLength(1)
  await release('reply')
  await waitFor(() => expect((send() as HTMLButtonElement).disabled).toBe(false))
})

test('scoring again while a reply is pending starts clean: the old reply is dropped and the page stays', async () => {
  await start()
  await waitFor(() => expect(chat()).toContain('hi from Aaron'))
  hold('reply')
  fireEvent.change(box(), { target: { value: 'hey' } })
  fireEvent.click(send())
  fireEvent.click(screen.getByRole('button', { name: 'Score again' }))
  await waitFor(() => expect(calls.filter((c) => c.url.endsWith('/crowd'))).toHaveLength(2))
  await waitFor(() => expect(chat()).toContain('hi from Aaron'))
  await release('reply')
  expect(chat()).not.toContain('re: hey')
  expect(screen.getByText(/of 24 want to meet you/)).toBeTruthy()
  fireEvent.change(box(), { target: { value: 'fresh start' } })
  expect((send() as HTMLButtonElement).disabled).toBe(false)
})

test('when he logs off: LOGGED OFF, the box closes, the chat stays, and a later round can match him again', async () => {
  replyFor = (b) => turn({ ...(b.him as Him), taps: 2, matched: false }, b.her as Her, 'calling it a night', { yes: false, ended: true })
  await start()
  await waitFor(() => expect(chat()).toContain('hi from Aaron'))
  fireEvent.change(box(), { target: { value: 'so' } })
  fireEvent.click(send())
  await waitFor(() => expect(screen.getByRole('status').textContent).toBe('LOGGED OFF'))
  expect(box().disabled).toBe(true)
  expect(chat()).toContain('hi from Aaron')
  fireEvent.click(screen.getByRole('button', { name: /Next round/ }))
  await waitFor(() => expect(box().disabled).toBe(false))
  expect(chat()).toContain('calling it a night')
})

// --- the science column ------------------------------------------------------------------------------------------------
test('a brain replay for an older tap is not shown as his latest', async () => {
  brainFor = (b) => ({ seed: ((b.him as Him).seed + 5) % 128, n_frames: 10, pre_frames: 2, groups: { p1: [1, 2] }, frames: { frame: [], neuron: [], count: [] } })
  await start()
  await waitFor(() => expect(calls.some((c) => c.url.endsWith('/brain'))).toBe(true))
  expect(document.querySelector('.dt-traces')).toBeNull()
})

test('the brain shows only while the engine answers', async () => {
  brainFor = (b) => ({ seed: ((b.him as Him).seed + (b.him as Him).taps - 1) % 128, n_frames: 10, pre_frames: 2, groups: { p1: [1, 2] },
    frames: { frame: [], neuron: [], count: [] } })
  await start()
  await waitFor(() => expect(document.querySelector('.dt-traces')).toBeTruthy())
  cleanup(); calls = []
  brainFor = () => null   // 503: engine off
  await start()
  await waitFor(() => expect(calls.some((c) => c.url.endsWith('/brain'))).toBe(true))
  await waitFor(() => expect(document.querySelector('.dt-brainp')).toBeNull())
})

test('the heatmap hover gives the exact chance from the table', async () => {
  await start()
  const cell = document.querySelectorAll('.dt-heat rect.cell')[2]   // very eager, scent 3
  fireEvent.mouseMove(cell, { clientX: 5, clientY: 5 })
  expect((await screen.findByRole('tooltip')).textContent).toContain(`${Math.round(100 * chanceAt('highest', 'none', 3))}% chance of a yes`)
})

test('the crowd chart counts the yeses in each mood', async () => {
  await start()
  const chart = document.querySelector('.dt-crowdc')!.textContent!
  // seeds 0-4 very eager (0, 3 matched), 5-14 eager (6, 9, 12 matched)
  expect(chart).toMatch(/very eager.*2 of 5/)
  expect(chart).toMatch(/eager.*3 of 10/)
})

// --- missing files and wording -----------------------------------------------------------------------------------------
test('status names the script to run when the grid or the face files are missing', async () => {
  status = { grid: false, faces: false, llm: false }
  render(<Dating />)
  expect(await screen.findByText(/run_dating_grid\.py/)).toBeTruthy()
  expect(screen.getByText(/fetch_face_models\.py/)).toBeTruthy()
})

test('the page text holds no development wording', async () => {
  await start()
  expect(document.body.textContent).not.toMatch(DEV_WORDING)
})
