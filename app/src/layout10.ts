// Round-10 dashboard geometry (plans/2026-11-28-round10-plan.md): which layout a width gets, and where the phone,
// brain and flow chart sit in the core. Pure functions of sizes; nothing here is about the model.

export type Mode = 'desk' | 'dock' | 'phone'

/** Desktop rails from 1100 px, a dock of tabbed plates from 760 px, three phone screens below. */
export function modeFor(width: number): Mode {
  return width >= 1100 ? 'desk' : width >= 760 ? 'dock' : 'phone'
}

export interface CoreGeometry {
  scale: number; compact: boolean; heroX: number; heroTop: number; heroW: number
  brainL: number; centerX: number; chartX: number; flowW: number
}

const GAP = 8          // between the phone and the verdict
const MARGIN = 12      // above and below the hero

/** Where the hero (the phone, plus the verdict when it sits under the phone), the brain's centre and the flow chart
 * sit in a core of W x H px. verdictH = 0 when the verdict sits under the flow chart instead (round 14). The phone is scaled down (never up) so that it (and any verdict
 * under it) fits the height; the brain is centred in the room between the hero and the chart, so the chart never
 * covers it. */
export function coreGeometry(W: number, H: number, phone: { w: number; h: number }, verdictH: number): CoreGeometry {
  const compact = H < 600
  const below = verdictH > 0 ? GAP + verdictH : 0
  const scale = Math.max(0.3, Math.min(1, (H - 2 * MARGIN - below) / phone.h))
  const heroX = Math.max(12, W * 0.025)
  const heroW = Math.max(phone.w * scale, compact ? 210 : 240)
  const heroTop = Math.max(MARGIN, (H - (phone.h * scale + below)) / 2)
  const flowW = Math.min(250, Math.max(190, W * 0.22))
  const chartX = W - flowW
  const brainL = heroX + heroW + 16
  return { scale, compact, heroX, heroTop, heroW, brainL, centerX: brainL + (chartX - brainL) / 2, chartX, flowW }
}

const TAN_HALF_FOV = Math.tan((45 / 2) * (Math.PI / 180))   // Brain3D's camera: fov 45
const BRAIN_W = 0.95   // the brain cloud's width and height in its own units (unit-radius layout, measured on screen)
const BRAIN_H = 1.7

/** How far the camera stands so the whole brain fits the room between the phone and the flow chart (round 14: the
 * full-size phone leaves less width), never nearer than the round-11 distance of 2.5. */
export function brainDistance(H: number, roomW: number, titleAndCaption = 150): number {
  const visible = (z: number) => 2 * z * TAN_HALF_FOV           // world units visible top to bottom at distance z
  const pxPerUnit = Math.min(Math.max(40, roomW - 24) / BRAIN_W, Math.max(40, H - titleAndCaption) / BRAIN_H)
  return Math.max(2.5, H / (pxPerUnit * visible(1)))
}

/** The dock (under 1100 px) shows one input plate and one output plate: picking a tab replaces the plate on its side. */
export function dockPick(sel: [string, string], id: string, sides: Record<string, 'in' | 'out'>): [string, string] {
  return sides[id] === 'in' ? [id, sel[1]] : [sel[0], id]
}
