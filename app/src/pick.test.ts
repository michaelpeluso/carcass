import { expect, test } from 'vitest'
import { pickNearest } from './pick'

test('returns -1 beyond maxPx', () => {
  const screen = new Float32Array([100, 100, 200, 200])
  expect(pickNearest(screen, new Uint8Array([0, 0]), 120, 100)).toBe(-1)
  expect(pickNearest(screen, new Uint8Array([1, 1]), 120, 100)).toBe(-1)   // the bias never reaches 20 px
  expect(pickNearest(screen, new Uint8Array([0, 0]), 104, 100)).toBe(0)
})

test('prefers a group member at equal distance', () => {
  const screen = new Float32Array([95, 100, 105, 100])
  expect(pickNearest(screen, new Uint8Array([0, 1]), 100, 100)).toBe(1)
  expect(pickNearest(screen, new Uint8Array([1, 0]), 100, 100)).toBe(0)
})

test('a much nearer background soma still wins', () => {
  const screen = new Float32Array([100, 100, 107, 100])
  expect(pickNearest(screen, new Uint8Array([0, 1]), 100.5, 100)).toBe(0)
})
