import { expect, test } from 'vitest'
import { groupCentroids } from './centroids'
import type { Layout } from './types'

const lay = (group: string[], side: string[], xyz: number[]): Layout =>
  ({ idx: group.map((_, i) => i), xyz, group, side, nt: group.map(() => ''), groups: {} })

test('null side when no member placed', () => {
  const c = groupCentroids(lay(['vab3', 'mal'], ['L', 'L'], [0, 0, 0, 1, 1, 1]))
  expect(c.vab3.R).toBeNull()
  expect(c.f_cells_fore).toEqual({ L: null, R: null })
})

test('midline member counts on both sides', () => {
  const c = groupCentroids(lay(['song_dn'], ['M'], [0.5, 0.2, -0.1]))
  expect(c.song_dn.L).toEqual([0.5, 0.2, -0.1])
  expect(c.song_dn.R).toEqual([0.5, 0.2, -0.1])
})

test('means match a hand-computed 3-soma example', () => {
  const c = groupCentroids(lay(['p1', 'p1', 'p1', ''], ['L', 'L', 'R', 'L'],
    [0, 0, 0, 2, 4, 6, -1, -1, -1, 9, 9, 9]))
  expect(c.p1.L).toEqual([1, 2, 3])
  expect(c.p1.R).toEqual([-1, -1, -1])
})

test('a member with no side counts toward neither', () => {
  const c = groupCentroids(lay(['mal', 'mal'], ['', 'R'], [5, 5, 5, 1, 1, 1]))
  expect(c.mal.L).toBeNull()
  expect(c.mal.R).toEqual([1, 1, 1])
})
