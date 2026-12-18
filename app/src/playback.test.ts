import { describe, expect, test } from 'vitest'
import { frameAt, frameActivity } from './playback'
import type { EncounterResult } from './types'

describe('frameAt', () => {
  test('clamps and scales by speed', () => {
    expect(frameAt(0, 1, 10, 100)).toBe(0)
    expect(frameAt(250, 0.25, 10, 100)).toBe(6) // 250 ms wall at quarter speed = 62.5 ms of model time
    expect(frameAt(1e9, 4, 10, 100)).toBe(99)
    expect(frameAt(-5, 1, 10, 100)).toBe(0)
  })
})

describe('frameActivity', () => {
  test('returns the counts of one frame by neuron', () => {
    const result = {
      frames: { frame: [0, 0, 2], neuron: [5, 7, 5], count: [1, 2, 3] },
    } as unknown as EncounterResult
    const act = frameActivity(result, 0)
    expect(act.get(5)).toBe(1)
    expect(act.get(7)).toBe(2)
    expect(frameActivity(result, 1).size).toBe(0)
    expect(frameActivity(result, 2).get(5)).toBe(3)
  })
})

import { eyeFrameFor } from './playback'

describe('eyeFrameFor', () => {
  test('is blank (null) before contact, then steps through the scene at its own frame length', () => {
    // encounter frames of 10 ms, 50 approach frames; the scene has 100 frames of 5 ms over the 500 ms window
    expect(eyeFrameFor(10, 50, 10, 5, 100)).toBeNull()
    expect(eyeFrameFor(50, 50, 10, 5, 100)).toBe(0)
    expect(eyeFrameFor(51, 50, 10, 5, 100)).toBe(2)
    expect(eyeFrameFor(99, 50, 10, 5, 100)).toBe(98)
    expect(eyeFrameFor(500, 50, 10, 5, 100)).toBe(99)
  })
})
