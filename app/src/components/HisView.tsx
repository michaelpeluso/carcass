// The eye module's "Illustration" (rounds 12-13; 2026-11-29): one generated scene for every fly, drawn each frame
// on a small canvas (a soft sky-to-ground background and our own simple fly with red eyes and wings) and shown through
// two hexagonal compound-eye mosaics, moving with the playback. It is not what the model saw: the model input (the
// "Model input" tab) is a dark disc through the flyvis eye, and the pheromone-only runs had no visual input at all.
import { useEffect, useMemo, useRef } from 'react'

const SIZE = 170          // canvas px per eye
const STEP = 8            // hex cell spacing in canvas px
const W = 2 * SIZE, H = SIZE   // the scene both eyes share; his front is the middle (x = W / 2)

/** Where the fly is in the shared scene at a playback frame: absent with no visual input; in front for a static
 *  scene; moving outward on his right or left for a target (front, then back, as the model's progressive dot);
 *  growing toward him for a loom. Before touch she waits at her start. */
export function flyPose(scene: string | null | undefined, frame: number, pre: number, n: number):
  { x: number; y: number; size: number } | null {
  if (!scene) return null
  const t = n <= 1 || frame < pre ? 0 : Math.min(1, (frame - pre) / Math.max(1, n - 1 - pre))
  if (scene === 'dot_right') return { x: W / 2 + 12 + 130 * t, y: H * 0.55, size: 46 }
  if (scene === 'dot_left') return { x: W / 2 - 12 - 130 * t, y: H * 0.55, size: 46 }
  if (scene === 'loom') return { x: W / 2, y: H * 0.55, size: 30 + 150 * t * t }
  return { x: W / 2, y: H * 0.58, size: 58 }      // static scene ('empty')
}

/** Hex cell centres filling a circle of the canvas (a compound eye's outline). */
export function hexGrid(size = SIZE, step = STEP): [number, number][] {
  const out: [number, number][] = []
  const r = size / 2 - step / 2, rowH = step * Math.sqrt(3) / 2
  for (let row = -Math.ceil(r / rowH); row <= Math.ceil(r / rowH); row++) {
    const y = row * rowH, off = (row & 1) * step / 2
    for (let x = -r - step + off; x <= r + step; x += step) if (x * x + y * y <= r * r) out.push([size / 2 + x, size / 2 + y])
  }
  return out
}

const GRID = hexGrid()

/** The shared scene: background, then the fly (seen from behind, wings out) at its pose. */
function drawScene(ctx: CanvasRenderingContext2D, pose: { x: number; y: number; size: number } | null) {
  const sky = ctx.createLinearGradient(0, 0, 0, H)
  sky.addColorStop(0, '#cfe3f2'); sky.addColorStop(0.55, '#e9eef0'); sky.addColorStop(0.56, '#c9b48f'); sky.addColorStop(1, '#a88f68')
  ctx.fillStyle = sky
  ctx.fillRect(0, 0, W, H)
  if (!pose) return
  const { x, y, size: s } = pose
  ctx.save()
  ctx.translate(x, y)
  ctx.fillStyle = 'rgba(40, 30, 20, 0.25)'                       // shadow
  ctx.beginPath(); ctx.ellipse(0, s * 0.42, s * 0.42, s * 0.1, 0, 0, Math.PI * 2); ctx.fill()
  ctx.fillStyle = 'rgba(225, 235, 245, 0.75)'                    // wings
  ctx.beginPath(); ctx.ellipse(-s * 0.32, -s * 0.02, s * 0.36, s * 0.14, -0.35, 0, Math.PI * 2); ctx.fill()
  ctx.beginPath(); ctx.ellipse(s * 0.32, -s * 0.02, s * 0.36, s * 0.14, 0.35, 0, Math.PI * 2); ctx.fill()
  ctx.fillStyle = '#c9954f'                                      // abdomen and thorax
  ctx.beginPath(); ctx.ellipse(0, s * 0.12, s * 0.2, s * 0.28, 0, 0, Math.PI * 2); ctx.fill()
  ctx.fillStyle = '#6b4424'                                      // stripes
  for (const dy of [0.08, 0.2, 0.31]) { ctx.fillRect(-s * 0.18, s * dy, s * 0.36, s * 0.04) }
  ctx.fillStyle = '#b8874f'
  ctx.beginPath(); ctx.ellipse(0, -s * 0.15, s * 0.17, s * 0.15, 0, 0, Math.PI * 2); ctx.fill()
  ctx.fillStyle = '#c08f57'                                      // head
  ctx.beginPath(); ctx.ellipse(0, -s * 0.32, s * 0.15, s * 0.11, 0, 0, Math.PI * 2); ctx.fill()
  ctx.fillStyle = '#b3261e'                                      // red eyes
  ctx.beginPath(); ctx.ellipse(-s * 0.11, -s * 0.33, s * 0.07, s * 0.08, 0, 0, Math.PI * 2); ctx.fill()
  ctx.beginPath(); ctx.ellipse(s * 0.11, -s * 0.33, s * 0.07, s * 0.08, 0, 0, Math.PI * 2); ctx.fill()
  ctx.restore()
}

function drawMosaic(canvas: HTMLCanvasElement | null, img: ImageData, side: 'left' | 'right', ground: string) {
  const ctx = canvas?.getContext('2d')
  if (!canvas || !ctx) return
  ctx.fillStyle = ground
  ctx.fillRect(0, 0, SIZE, SIZE)
  const r = STEP / Math.sqrt(3) + 0.6
  for (const [cx, cy] of GRID) {
    // the eyes overlap in front (binocular field): each sees 30% of its eye's width past the midline, so a fly in
    // front sits inside both round eyes instead of on the seam between them
    const px = Math.round((side === 'left' ? W / 2 - SIZE * 0.7 : W / 2 - SIZE * 0.3) + cx), py = Math.round(cy)
    const i = (Math.min(H - 1, py) * W + Math.min(W - 1, px)) * 4
    ctx.fillStyle = `rgb(${img.data[i]},${img.data[i + 1]},${img.data[i + 2]})`
    ctx.beginPath()
    for (let k = 0; k < 6; k++) {
      const a = Math.PI / 6 + (k * Math.PI) / 3
      ctx[k ? 'lineTo' : 'moveTo'](cx + r * Math.cos(a), cy + r * Math.sin(a))
    }
    ctx.fill()
  }
}

export default function HisView({ scene, frame, pre, n, ground }: { scene: string | null | undefined; frame: number;
  pre: number; n: number; ground: string }) {
  const left = useRef<HTMLCanvasElement>(null)
  const right = useRef<HTMLCanvasElement>(null)
  const work = useMemo(() => (typeof document === 'undefined' ? null : document.createElement('canvas')), [])
  const pose = flyPose(scene, frame, pre, n)
  useEffect(() => {
    if (!work) return
    work.width = W; work.height = H
    const ctx = work.getContext('2d')
    if (!ctx) return
    drawScene(ctx, pose)
    const img = ctx.getImageData(0, 0, W, H)
    drawMosaic(left.current, img, 'left', ground)
    drawMosaic(right.current, img, 'right', ground)
  }, [work, pose?.x, pose?.y, pose?.size, ground])   // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div className="eyes his-view">
      <figure><canvas ref={left} width={SIZE} height={SIZE} aria-label="left eye (illustration)" /></figure>
      <figure><canvas ref={right} width={SIZE} height={SIZE} aria-label="right eye (illustration)" /></figure>
    </div>
  )
}
