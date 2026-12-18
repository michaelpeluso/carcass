import { expect, test } from 'vitest'
import { dockPick, modeFor } from './layout10'

test('modeFor: desk from 1100 px, dock from 760 px, phone below', () => {
  expect(modeFor(1920)).toBe('desk')
  expect(modeFor(1100)).toBe('desk')
  expect(modeFor(1099)).toBe('dock')
  expect(modeFor(760)).toBe('dock')
  expect(modeFor(759)).toBe('phone')
  expect(modeFor(390)).toBe('phone')
})

import { coreGeometry } from './layout10'

const PHONE = { w: 268, h: 610 }

test('coreGeometry: phone, brain centre and flow chart sit apart, left to right', () => {
  for (const [W, H] of [[800, 620], [1400, 1000], [1000, 520]]) {
    const g = coreGeometry(W, H, PHONE, 130)
    expect(g.heroX + g.heroW).toBeLessThanOrEqual(g.brainL)
    expect(g.brainL).toBeLessThan(g.centerX)
    expect(g.centerX).toBeLessThan(g.chartX)
    expect(g.chartX + g.flowW).toBeLessThanOrEqual(W)
  }
})

test('coreGeometry: the phone and verdict always fit the core height; never scaled up', () => {
  for (const H of [480, 620, 900, 1400]) {
    const g = coreGeometry(900, H, PHONE, 130)
    expect(g.scale).toBeLessThanOrEqual(1)
    expect(g.heroTop + PHONE.h * g.scale + 8 + 130).toBeLessThanOrEqual(H)
  }
})

test('coreGeometry: the verdict goes compact under 600 px of height', () => {
  expect(coreGeometry(900, 599, PHONE, 130).compact).toBe(true)
  expect(coreGeometry(900, 600, PHONE, 130).compact).toBe(false)
})

test('dockPick: the dock shows one input and one output plate; a tab replaces the plate on its own side', () => {
  const sides = { senses: 'in', eyes: 'in', state: 'in', activity: 'out', tug: 'out', raster: 'out', chem: 'out' } as const
  expect(dockPick(['senses', 'activity'], 'state', sides)).toEqual(['state', 'activity'])
  expect(dockPick(['senses', 'activity'], 'raster', sides)).toEqual(['senses', 'raster'])
  expect(dockPick(['senses', 'activity'], 'senses', sides)).toEqual(['senses', 'activity'])
})

import { brainDistance } from './layout10'

test('brainDistance: never nearer than 2.5; a narrower room moves the camera back so the brain fits (round 14)', () => {
  expect(brainDistance(1200, 2000)).toBe(2.5)
  expect(brainDistance(820, 300)).toBeGreaterThan(brainDistance(820, 400))
  expect(brainDistance(820, 400)).toBeGreaterThan(2.5)
})
