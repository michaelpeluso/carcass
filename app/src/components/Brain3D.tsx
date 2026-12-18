// The whole connectome as a soma cloud (DEC-047): every neuron with a soma position, courtship groups tinted, neurons
// that fire in the current frame glowing, with a short afterglow so single spikes stay visible.
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { OrbitControls } from '@react-three/drei'
import { useEffect, useMemo, useRef } from 'react'
import * as THREE from 'three'
import type { SideCentroids } from '../centroids'
import { pickNearest } from '../pick'
import { frameActivity } from '../playback'
import { usePalette, type Palette } from '../theme'
import type { EncounterResult, Layout } from '../types'

const DECAY = 0.82
const MAX_GLOW = 30000
const ROTATION: [number, number, number] = [Math.PI / 2, 0, 0]   // MaleCNS z runs down the nerve cord: stand it up
const OFFSET: [number, number, number] = [0, 0.47, 0]   // round 14: up, so the cord clears the caption

export type ScreenPoints = Record<string, { L: [number, number] | null; R: [number, number] | null }>

// Projects each group's left and right centroid to canvas pixels every frame, after the cloud's own rotation and
// the camera's orbit, and reports them only when one moves by half a pixel or more.
function Projector({ centroids, onProject }: { centroids: Record<string, SideCentroids>;
  onProject: (pts: ScreenPoints) => void }) {
  const { camera, size } = useThree()
  const anchor = useRef<THREE.Group>(null)
  const last = useRef<ScreenPoints | null>(null)
  const v = useMemo(() => new THREE.Vector3(), [])
  useFrame(() => {
    if (!anchor.current) return
    anchor.current.updateMatrixWorld()
    const out: ScreenPoints = {}
    let moved = last.current === null
    for (const [g, c] of Object.entries(centroids)) {
      const side = (p: [number, number, number] | null, prev?: [number, number] | null): [number, number] | null => {
        if (!p) return null
        v.set(p[0], p[1], p[2]).applyMatrix4(anchor.current!.matrixWorld).project(camera)
        const xy: [number, number] = [(v.x + 1) / 2 * size.width, (1 - v.y) / 2 * size.height]
        if (!prev || Math.abs(prev[0] - xy[0]) >= 0.5 || Math.abs(prev[1] - xy[1]) >= 0.5) moved = true
        return xy
      }
      out[g] = { L: side(c.L, last.current?.[g]?.L), R: side(c.R, last.current?.[g]?.R) }
    }
    if (moved) { last.current = out; onProject(out) }
  })
  return <group ref={anchor} rotation={ROTATION} position={OFFSET} />
}

// Two layers: every soma, dim and opaque (dense regions never wash out), and the neurons firing now, large and
// additive, with an afterglow that fades over a few frames. MaleCNS z runs from the brain down the nerve cord, so the
// cloud is turned to stand upright.
function Cloud({ layout, result, frame, palette }: { layout: Layout; result: EncounterResult | null; frame: number;
  palette: Palette }) {
  const glowGeom = useRef<THREE.BufferGeometry>(null)
  const { positions, base, slot, tint, paper } = useMemo(() => {
    const n = layout.idx.length
    const BASE = new THREE.Color(palette.somaBase)
    const GLOW = new THREE.Color(palette.stage.spike)
    const positions = new Float32Array(layout.xyz)
    const base = new Float32Array(n * 3)
    const tint = new Float32Array(n * 3)
    const maxIdx = layout.idx.reduce((a, b) => Math.max(a, b), 0)
    const slot = new Int32Array(maxIdx + 1).fill(-1)
    layout.idx.forEach((id, i) => {
      slot[id] = i
      const g = layout.group[i]
      const c = g ? new THREE.Color(palette.groups[g]).multiplyScalar(0.8) : BASE
      base.set([c.r, c.g, c.b], i * 3)
      // round 13: a firing soma outside the courtship groups glows in its transmitter's colour (the Messengers panel's)
      const nt = palette.transmitters[layout.nt[i]]
      const t = g ? new THREE.Color(palette.groups[g]) : nt ? new THREE.Color(nt) : GLOW
      tint.set([t.r, t.g, t.b], i * 3)
    })
    const p = new THREE.Color(palette.stage.paper)
    return { positions, base, slot, tint, paper: [p.r, p.g, p.b] }
  }, [layout, palette])
  const glow = useMemo(() => new Float32Array(layout.idx.length), [layout])
  const glowPos = useMemo(() => new Float32Array(MAX_GLOW * 3), [])
  const glowCol = useMemo(() => new Float32Array(MAX_GLOW * 3), [])
  const target = useRef(frame)
  target.current = frame
  const shown = useRef(-1)

  useEffect(() => { glow.fill(0); shown.current = -1 }, [result, glow])

  useFrame(() => {
    if (!glowGeom.current || shown.current === target.current) return
    if (target.current < shown.current) glow.fill(0)
    if (result) {
      for (const [id, count] of frameActivity(result, target.current)) {
        const i = id < slot.length ? slot[id] : -1
        if (i >= 0) glow[i] = Math.min(0.9, glow[i] + 0.6 + 0.1 * count)   // capped: a burst reads as many small lights
      }
    }
    let m = 0
    for (let i = 0; i < glow.length && m < MAX_GLOW; i++) {
      if (glow[i] < 0.04) { glow[i] = 0; continue }
      const k = glow[i]
      glowPos[m * 3] = positions[i * 3]; glowPos[m * 3 + 1] = positions[i * 3 + 1]; glowPos[m * 3 + 2] = positions[i * 3 + 2]
      for (let c = 0; c < 3; c++) glowCol[m * 3 + c] = paper[c] + (tint[i * 3 + c] - paper[c]) * k  // paper -> tint
      glow[i] *= DECAY
      m++
    }
    glowGeom.current.setDrawRange(0, m)
    ;(glowGeom.current.getAttribute('position') as THREE.BufferAttribute).needsUpdate = true
    ;(glowGeom.current.getAttribute('color') as THREE.BufferAttribute).needsUpdate = true
    shown.current = target.current
  })

  return (
    <group rotation={ROTATION} position={OFFSET}>
      {/* round 14: fixed draw order, the faint cloud first and the glow after, so lit neurons stay bright from every
          angle (both are transparent at one position, so three.js's distance sort left their order to chance) */}
      <points renderOrder={0}>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" args={[positions, 3]} />
          <bufferAttribute attach="attributes-color" args={[base, 3]} />
        </bufferGeometry>
        <pointsMaterial size={0.007} vertexColors transparent opacity={0.4} depthWrite={false} sizeAttenuation />
      </points>
      <points renderOrder={1}>
        <bufferGeometry ref={glowGeom}>
          <bufferAttribute attach="attributes-position" args={[glowPos, 3]} />
          <bufferAttribute attach="attributes-color" args={[glowCol, 3]} />
        </bufferGeometry>
        <pointsMaterial size={0.016} vertexColors transparent opacity={1}
          blending={palette.stage.blend === 'add' ? THREE.AdditiveBlending : THREE.NormalBlending}
          depthWrite={false} sizeAttenuation />
      </points>
    </group>
  )
}

// Click to inspect (off by default): on a click, every soma is projected to canvas pixels on the CPU with the same
// transforms the GPU uses, and the nearest is picked (study-group members get a small bias, pick.ts).
function Picker({ layout, onPick }: { layout: Layout; onPick: (idx: number) => void }) {
  const { camera, size, gl } = useThree()
  const anchor = useRef<THREE.Group>(null)
  const mask = useMemo(() => Uint8Array.from(layout.group, (g) => (g ? 1 : 0)), [layout])
  useEffect(() => {
    const el = gl.domElement
    const click = (e: MouseEvent) => {
      if (!anchor.current) return
      const r = el.getBoundingClientRect()
      anchor.current.updateMatrixWorld()
      const m = new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)
        .multiply(anchor.current.matrixWorld).elements
      const n = layout.idx.length
      const screen = new Float32Array(2 * n)
      const xyz = layout.xyz
      for (let i = 0; i < n; i++) {
        const x = xyz[3 * i], y = xyz[3 * i + 1], z = xyz[3 * i + 2]
        const w = m[3] * x + m[7] * y + m[11] * z + m[15]
        if (w <= 0) { screen[2 * i] = -1e9; screen[2 * i + 1] = -1e9; continue }
        screen[2 * i] = ((m[0] * x + m[4] * y + m[8] * z + m[12]) / w + 1) / 2 * size.width
        screen[2 * i + 1] = (1 - (m[1] * x + m[5] * y + m[9] * z + m[13]) / w) / 2 * size.height
      }
      const i = pickNearest(screen, mask, e.clientX - r.left, e.clientY - r.top)
      if (i >= 0) onPick(layout.idx[i])
    }
    el.addEventListener('click', click)
    el.style.cursor = 'crosshair'
    return () => { el.removeEventListener('click', click); el.style.cursor = '' }
  }, [camera, size, gl, layout, mask, onPick])
  return <group ref={anchor} rotation={ROTATION} position={OFFSET} />
}

let ringTexture: THREE.Texture | null = null
function ring(): THREE.Texture {
  if (ringTexture) return ringTexture
  const c = document.createElement('canvas')
  c.width = c.height = 64
  const x = c.getContext('2d')!
  x.strokeStyle = '#ffffff'
  x.lineWidth = 6
  x.beginPath(); x.arc(32, 32, 26, 0, Math.PI * 2); x.stroke()
  ringTexture = new THREE.CanvasTexture(c)
  return ringTexture
}

// Rings on the selected neuron's group (or on the neuron alone when it is in no study group), drawn in the cloud's
// own space so they turn with it.
function Rings({ layout, members, colour }: { layout: Layout; members: number[]; colour: string }) {
  const positions = useMemo(() => {
    const slot = new Map(layout.idx.map((id, i) => [id, i]))
    const out: number[] = []
    for (const id of members) {
      const i = slot.get(id)
      if (i !== undefined) out.push(layout.xyz[3 * i], layout.xyz[3 * i + 1], layout.xyz[3 * i + 2])
    }
    return new Float32Array(out)
  }, [layout, members])
  if (!positions.length) return null
  return (
    <group rotation={ROTATION} position={OFFSET}>
      <points key={positions.length}>
        <bufferGeometry><bufferAttribute attach="attributes-position" args={[positions, 3]} /></bufferGeometry>
        <pointsMaterial size={members.length > 1 ? 0.03 : 0.06} map={ring()} color={colour} transparent
          depthWrite={false} depthTest={false} sizeAttenuation />
      </points>
    </group>
  )
}

// Moves the camera along its line of sight to `distance` from the centre (round 14: the stage picks a distance that
// fits the brain between the phone and the flow chart); orbiting keeps working.
function CameraDistance({ distance }: { distance: number }) {
  const { camera } = useThree()
  useEffect(() => {
    camera.position.setLength(distance)
    camera.updateProjectionMatrix()
  }, [camera, distance])
  return null
}

// Shifts the rendered view so the brain's centre sits at centerX (canvas px) instead of the canvas middle, as the
// round-9 stage places it between the left cards and the flow chart. Projection and picking read the same camera.
function ViewOffset({ centerX }: { centerX: number }) {
  const { camera, size } = useThree()
  useEffect(() => {
    const cam = camera as THREE.PerspectiveCamera
    cam.setViewOffset(size.width, size.height, size.width / 2 - centerX, 0, size.width, size.height)
    cam.updateProjectionMatrix()
    return () => { cam.clearViewOffset(); cam.updateProjectionMatrix() }
  }, [camera, size, centerX])
  return null
}

export default function Brain3D(props: { layout: Layout | null; result: EncounterResult | null; frame: number;
  height?: number | string; centroids?: Record<string, SideCentroids>; onProject?: (pts: ScreenPoints) => void
  inspect?: boolean; onPick?: (idx: number) => void; rings?: number[]; centerX?: number; transparent?: boolean
  distance?: number }) {
  const palette = usePalette()
  return (
    <div className="imaging" style={{ height: props.height ?? '100%', minHeight: 280, overflow: 'hidden',
      background: props.transparent ? 'transparent' : palette.imaging }}>
      {props.layout ? (
        <Canvas camera={{ position: [0, 0, 2.5], fov: 45 }} dpr={[1, 2]} gl={{ alpha: true }}>
          {props.centerX !== undefined && <ViewOffset centerX={props.centerX} />}
          {props.distance !== undefined && <CameraDistance distance={props.distance} />}
          <Cloud layout={props.layout} result={props.result} frame={props.frame} palette={palette} />
          {props.centroids && props.onProject && <Projector centroids={props.centroids} onProject={props.onProject} />}
          {props.inspect && props.onPick && <Picker layout={props.layout} onPick={props.onPick} />}
          {props.rings && props.rings.length > 0 && <Rings layout={props.layout} members={props.rings} colour={palette.stage.spike} />}
          {/* round 14: keeps turning after a meeting too; still while inspecting */}
          <OrbitControls enablePan={false} enableRotate={!props.inspect} autoRotate={!props.inspect}
            autoRotateSpeed={0.6} />
        </Canvas>
      ) : <div className="muted small" style={{ padding: 16 }}>Loading 141,000 somas...</div>}
    </div>
  )
}
