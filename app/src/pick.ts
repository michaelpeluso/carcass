// Click-to-inspect picking (DEC-047, round 9): the soma nearest the click on screen, with a small bias toward the
// study's group members (30 px²), as the round-9 design did. -1 when nothing lies within maxPx.

/** screen: x, y per soma (canvas px); groupMask: 1 for study-group members. Returns the soma's layout position. */
export function pickNearest(screen: Float32Array, groupMask: Uint8Array, mx: number, my: number, maxPx = 8): number {
  let best = -1
  let bestD = maxPx * maxPx
  const n = groupMask.length
  for (let i = 0; i < n; i++) {
    const dx = screen[2 * i] - mx
    const dy = screen[2 * i + 1] - my
    const d2 = dx * dx + dy * dy
    if (d2 > (maxPx + 2) * (maxPx + 2)) continue
    const d = d2 - (groupMask[i] ? 30 : 0)
    if (d < bestD) { bestD = d; best = i }
  }
  return best
}
