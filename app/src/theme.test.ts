/// <reference types="node" />
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { expect, test } from 'vitest'
import { THEMES } from './theme'

// read from disk: vitest serves CSS imports empty, even with ?raw
const css = readFileSync(resolve(__dirname, 'theme.css'), 'utf8')

// 2026-11-29: the dashboard must change with the page style. Its colours live only in the two theme blocks.
test('dashboard rules read colour roles: no colour literal outside the per-style .r10 blocks', () => {
  expect(css.length).toBeGreaterThan(1000)
  // the dating page is dark in every style (user 2026-12-16), so its own dark block is a per-style block too
  const rules = css.split('}').filter((r: string) => r.includes('.r10') && !/html(:not\(\[data-theme\]\)|\[data-theme='\w+'\]) \.r10 \{/.test(r)
    && !r.includes('html .r10.dating.dark {'))
  for (const r of rules) expect(r, r.trim().slice(0, 80)).not.toMatch(/#[0-9a-fA-F]{3,8}\b|rgba?\(/)
})

test('both page styles set the dashboard roles, and each palette says how the brain draws on its page', () => {
  for (const id of ['instrument', 'journal']) expect(css).toContain(`html[data-theme='${id}'] .r10 {`)
  for (const t of Object.values(THEMES)) expect(['add', 'mix']).toContain(t.stage.blend)
  expect(THEMES.journal.stage.blend).toBe('mix')
})

// Shared look (DEC-054): golden-ratio sizes, fonts per style, all bundled locally.
const block = (id: string) => css.slice(css.indexOf(id === 'journal' ? "html, html[data-theme='journal'] {" : `html[data-theme='${id}'] {`)).split('}')[0]

test('both styles set the golden-ratio size tokens', () => {
  for (const t of ['--fs-body: 13px', '--fs-h: 21px', '--fs-title: 34px', '--fs-label: 11px', '--lh: 1.618', 'font-size-adjust: 0.5'])
    expect(css).toContain(t)
})

test('each style names its fonts', () => {
  const ins = block('instrument'), jou = block('journal')
  expect(ins).toMatch(/--font: 'Inter'/)
  expect(ins).toMatch(/--font-head: 'IBM Plex Sans'/)
  expect(jou).toMatch(/--font: 'IBM Plex Serif'/)
  expect(jou).toMatch(/--font-head: 'Times New Roman'/)
  for (const b of [ins, jou]) expect(b).toMatch(/--font-mono: 'IBM Plex Mono'/)
})

test('no remote fonts: everything is bundled', () => {
  const main = readFileSync(resolve(__dirname, 'main.tsx'), 'utf8')
  for (const s of [css, main]) { expect(s).not.toContain('googleapis'); expect(s).not.toMatch(/url\(['"]?https?:/) }
  expect(main).toContain('@fontsource/inter')
  expect(main).toContain('@fontsource/ibm-plex-serif')
})

test('long-page sections leave room for the sticky top bar and have no lines between them', () => {
  const sec = css.split('}').filter((r: string) => /\.sec\s*\{/.test(r.split('{')[0] + '{'))
  expect(sec.some((r: string) => r.includes('scroll-margin-top'))).toBe(true)
  for (const r of sec) expect(r).not.toMatch(/border-top/)
  expect(css).not.toContain('mind-sec')
})

// 2026-12-04: on a narrow window the "fitted, not measured" badge ran into the Source column's [n]. The badge
// never wraps, so the Type column takes a fixed width that holds the longest label ("Display setting"), not a share
// of the table.
test('the Parameters table sizes its Type column to the badge, not as a share of the table', () => {
  const rule = css.match(/\.ledger-table th:nth-child\(3\) \{ width: ([\d.]+)(\w+|%); \}/)
  expect(rule, 'Type column width rule').not.toBeNull()
  expect(rule![2]).toBe('em')
  expect(Number(rule![1])).toBeGreaterThanOrEqual(9)
})

// The Limitations table reuses the Parameters table's look, but its Type column is second and its effect column
// carries most of the text (seen 2026-12-06: the Parameters widths left the effect column a narrow strip).
test('the Limitations table sizes its own columns: Type to the badge, the effect column widest', () => {
  const w = (n: number) => css.match(new RegExp(String.raw`\.ledger-table\.lim-reader th:nth-child\(${n}\) \{ width: ([\d.]+)(em|%); \}`))
  expect(w(2)?.[2], 'Type column in em').toBe('em')
  expect(w(3)?.[2], 'effect column as a share').toBe('%')
  expect(Number(w(3)![1])).toBeGreaterThanOrEqual(40)
  expect(w(4)?.[2], 'Sources column as a share').toBe('%')
})

// TODO 17 (2026-12-09): soft scroll bars, 6 px, no gutter, colour-only hover, in each style's colours.
test('scroll bars: 6 px rounded thumb in theme colours, transparent track, colour-only hover', () => {
  const rule = (sel: string) => css.slice(css.indexOf(sel + ' {')).split('}')[0]
  expect(rule('::-webkit-scrollbar')).toMatch(/width: 6px;[^]*height: 6px;/)
  expect(rule('::-webkit-scrollbar-track')).toContain('background: transparent')
  expect(rule('::-webkit-scrollbar-corner')).toContain('background: transparent')
  expect(rule('::-webkit-scrollbar-thumb')).toMatch(/background: var\(--line\);[^]*border-radius: 999px/)
  const hover = rule('::-webkit-scrollbar-thumb:hover')
  expect(hover).toContain('background: var(--muted)')
  expect(hover).not.toMatch(/width|height|border/)
})

test('scrollbar-width/colour only in the Firefox block (Chrome skips ::-webkit-scrollbar where they are set)', () => {
  const ff = css.indexOf('@supports (-moz-appearance: none)')
  expect(ff).toBeGreaterThan(-1)
  const end = ff + (css.slice(ff).match(/^[^]*?\}\s*\}/)?.[0].length ?? 0)   // the block's closing brace (CRLF-safe)
  const outside = css.slice(0, ff) + css.slice(end)
  const hits = outside.match(/scrollbar-(width|color):[^;]*;/g) ?? []
  expect(hits).toEqual(['scrollbar-width: none;'])
  expect(css.slice(ff)).toContain('scrollbar-color: var(--line) transparent')
})
