// Keeps the Limitations page's reader text (limitations.ts) in step with the project's records: every scaffold in
// ledger/scaffolds.yaml and every open issue it names is summarised once or left out with a reason, every
// fitted value in ledger/params.yaml has reader text, and every citation is in ledger/literature.yaml.
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { expect, test } from 'vitest'
import { FITTED, LEFT_OUT, LIMIT_GROUPS, LIMITATIONS } from './limitations'
import { DEV_WORDING } from './pages/devWording.testutil'

const repo = (p: string) => readFileSync(resolve(__dirname, '../..', p), 'utf8')

const scaffoldIds = [...repo('ledger/scaffolds.yaml').split(/^choices:/m)[0].matchAll(/^ {2}"([BC]\d+)":/gm)].map((m) => m[1])

const openIssueIds = [...new Set([...LIMITATIONS.flatMap((l) => l.records), ...Object.keys(LEFT_OUT)]
  .filter((r) => r.startsWith('ISS-')))]

function fittedKeys(): string[] {
  const out: string[] = []
  let group = ''
  for (const line of repo('ledger/params.yaml').split(/\r?\n/)) {
    const g = line.match(/^([a-z_0-9]+):\s*(#.*)?$/)   // a group header, often with a trailing comment
    if (g) { group = g[1]; continue }
    const e = line.match(/^ {2}([a-z_0-9]+):\s*\{.*\bnote:\s*["']?fitted, not measured/)
    if (e && group) out.push(`${group}.${e[1]}`)
  }
  return out
}

const literatureKeys = new Set([...repo('ledger/literature.yaml').split(/^files:/m)[0]
  .matchAll(/^ {2}([a-z][a-z0-9_]+):\s*$/gm)].map((m) => m[1]))

test('the records are read: 23 scaffolds, the open issues and the six fitted values', () => {
  expect(scaffoldIds).toHaveLength(23)
  expect(openIssueIds).toContain('ISS-011')
  expect(openIssueIds).not.toContain('ISS-004')
  expect(fittedKeys()).toHaveLength(6)
  expect(literatureKeys.has('shiu2024')).toBe(true)
})

test('every scaffold and open issue is covered once or left out with a reason', () => {
  const covered = [...LIMITATIONS.flatMap((l) => l.records), ...Object.keys(LEFT_OUT)]
  expect(new Set(covered).size).toBe(covered.length)
  expect(new Set(covered)).toEqual(new Set([...scaffoldIds, ...openIssueIds]))
})

test('FITTED keys equal the fitted ledger entries', () => {
  expect(new Set(Object.keys(FITTED))).toEqual(new Set(fittedKeys()))
})

test('entries: unique ids, known groups, every group used, sources in the catalogue', () => {
  expect(LIMITATIONS).toHaveLength(29)
  const ids = LIMITATIONS.map((l) => l.id)
  expect(new Set(ids).size).toBe(ids.length)
  const groups = LIMIT_GROUPS.map(([g]) => g)
  expect(groups).toEqual(['wiring', 'neuromod', 'senses', 'readout', 'states', 'vision', 'experiments'])
  for (const l of LIMITATIONS) expect(groups, l.id).toContain(l.group)
  for (const g of groups) expect(LIMITATIONS.some((l) => l.group === g), g).toBe(true)
  for (const [k, f] of Object.entries(FITTED)) expect(groups, k).toContain(f.group)
  for (const s of [...LIMITATIONS.flatMap((l) => l.sources), ...Object.values(FITTED).flatMap((f) => f.sources)])
    expect(literatureKeys.has(s), s).toBe(true)
  // every entry cites at least one catalogued paper, except one whose studies are named in its text and not catalogued
  for (const l of LIMITATIONS) if (l.id !== 'neuropeptides') expect(l.sources.length, l.id).toBeGreaterThan(0)
  // entries run in group order, so the page and the file read the same way
  const order = LIMITATIONS.map((l) => groups.indexOf(l.group))
  expect(order).toEqual([...order].sort((a, b) => a - b))
})

test('reader text has no development wording and no issue ids', () => {
  const texts = [...LIMITATIONS.flatMap((l) => [l.title, l.sci, l.effect, l.given, l.missing, l.fix]),
    ...Object.values(FITTED).map((f) => f.effect), ...Object.values(LEFT_OUT)]
  for (const s of texts) {
    expect(s.trim(), s).not.toBe('')
    expect(s).not.toMatch(DEV_WORDING)
    expect(s).not.toMatch(/\bISS\b/)
  }
})
