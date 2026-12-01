import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { useTexture, Clone } from '@react-three/drei'
import { MeshSurfaceSampler } from 'three/examples/jsm/math/MeshSurfaceSampler.js'
import * as THREE from 'three'
import { at, FLAVOURS } from '../content.js'
import { tl, S, seg, clamp01, lerp, keys, applyKeys, useModel, mulberry32 } from '../timeline.js'
import { SHELF_POSITION, SHELF_SCALE, SHELF_YAW, shelfSlot } from './Shelf.jsx'
import { MAP_POSITION, MAP_ROTATION, MAP_SCALE, NATIONAL_PILLAR, DRIZZL_PILLAR } from './Positioning.jsx'
import { TRY_POSITION, BELIEVE_POSITION } from './Journey.jsx'

const BORN = at('born-1')
const BOTTLE_AT_BIRTH = { pos: new THREE.Vector3(1.73, -1.12, 0), scale: S * 0.8 }
const FRONT = [0, 0, 0]
const SHELF_FACE = [0, SHELF_YAW, 0]
const MAP_FACE = [0, MAP_ROTATION[1], 0]
const MAP_EULER = new THREE.Euler(...MAP_ROTATION)
const onPillar = (p) => new THREE.Vector3(...p).multiplyScalar(MAP_SCALE).applyEuler(MAP_EULER).add(new THREE.Vector3(...MAP_POSITION)).toArray()

const BOX_KEYS = keys([
  ['hero', 0, [1.5, -1.0, 0], [0.12, -0.55, 0], S],
  ['hist-1', 0, [2.55, 1.25, -1], FRONT, 0],
  ['reach-2', 0, [1.8, -1.65, 0], FRONT, 0],
  ['chal-1', 0, [1.6, -1.1, -0.4], [0.08, -0.25, 0], S],
  ['chal-2', 0, [2.65, 1.2, -1.2], FRONT, 0],
  ['res-1', 0, [1.94, -1.62, -0.2], [0.12, -0.22, 0], S * 0.72],
  ['res-2', 0, [3.03, -1.53, -1.05], [0.12, -0.26, 0], S * 0.57],
  ['test-1', 0, [1.82, -1.38, -0.2], [0.12, -0.25, 0], S * 0.82],
  ['test-2', 0, [1.82, -1.38, -0.2], [0.12, -0.25, 0], S * 0.82],
  ['born-1', -0.66, [1.4, -1.6, -0.12], [0.48, 0, 0], S],
  ['born-1', -0.38, [1.24, -1.78, -0.15], [0.48, 0, 0], S],
  ['born-1', 0, [0.98, -1.81, -0.15], [0.48, -0.17, 0], S * 0.79],
  ['born-2', -0.2, [0.9, -2.65, -0.5], FRONT, 0],
  ['mkt-2', 0, [0.65, -1.55, 0], FRONT, 0],
  ['vis-1', 0, [1.03, -1.31, -0.15], [0.1, -0.3, 0], S * 0.78],
  ['vis-2', 0, [1.03, -1.31, -0.15], [0.1, -0.3, 0], S * 0.78],
  ['pos-1', 0, onPillar(NATIONAL_PILLAR), MAP_FACE, S * 0.36 * MAP_SCALE],
  ['grow-1', 0, [2.65, 1.3, -1.4], FRONT, 0],
  ['p-evidence', 0, [0.9, -1.45, 0], FRONT, 0],
  ['sol-1', 0, [1.02, -1.25, -0.12], [0.13, -0.28, 0], S * 0.77],
  ['sol-2', 0, [0.85, -1.5, -0.7], FRONT, 0],
  ['plan-2', 0, [0.85, -1.55, 0], FRONT, 0],
  ['close-1', 0, [1.02, -1.3, -0.12], [0.1, -0.3, 0], S * 0.77],
  ['close-2', 0, [-1.5, -1.59, 0], [0.1, -0.3, 0], S * 0.85],
])

function bottleKeys(slot) {
  const hover = slot.clone().add(new THREE.Vector3(0, 0.1, 0.73)).toArray()
  const approach = slot.clone().add(new THREE.Vector3(0, 0.32, 0.55)).toArray()
  return keys([
    ['born-1', 0, BOTTLE_AT_BIRTH.pos.toArray(), FRONT, BOTTLE_AT_BIRTH.scale],
    ['born-2', 0, [1.45, -1.5, 0], FRONT, S],
    ['launch-1', 0, [1.62, -1.45, -0.3], FRONT, S * 0.9],
    ['launch-2', 0, [1.62, -1.4, -0.3], FRONT, S * 0.9],
    ['mkt-1', 0, [1.65, -1.35, 0], FRONT, S],
    ['mkt-2', 0, hover, FRONT, 5.7],
    ['vis-1', 0, [2.29, -1.31, -0.15], FRONT, S * 0.76],
    ['vis-2', 0, [2.29, -1.31, -0.15], FRONT, S * 0.76],
    ['pos-1', 0, onPillar(DRIZZL_PILLAR), MAP_FACE, S * 0.36 * MAP_SCALE],
    ['grow-1', 0, [2.9, 1.3, -1.4], FRONT, 0],
    ['comp-2', -1, [2.05, -1.5, 0.36], FRONT, 0],
    ['comp-2', -0.4, [1.52, -0.36, 0.46], SHELF_FACE, 3.2],
    ['comp-2', -0.22, approach, SHELF_FACE, 4.2],
    ['comp-2', 0, slot.toArray(), SHELF_FACE, 3.5],
    ['p-product', -0.72, hover, SHELF_FACE, 3.8],
    ['p-product', 0, [2.55, 1.7, -1], FRONT, 0],
    ['p-evidence', 0, [2.35, -1.45, 0], FRONT, 0],
    ['sol-1', 0, [2.28, -1.27, -0.17], FRONT, S * 0.77],
    ['sol-2', 0, [2.22, -1.74, 0.05], FRONT, 6.1],
    ['journey', 0, BELIEVE_POSITION, FRONT, 8],
    ['pilot-1', 0, [2.7, 1.25, -1.35], FRONT, 0],
    ['plan-2', 0, [2.3, -1.55, 0], FRONT, 0],
    ['close-1', 0, [2.28, -1.32, -0.14], FRONT, S * 0.76],
    ['close-2', 0, [0, -1.59, 0], FRONT, S * 0.7],
  ])
}

const SACHET_KEYS = keys([
  ['sol-1', 0, [1.08, -1.95, 0], FRONT, 0],
  ['sol-2', 0, [1.02, -1.71, 0.04], [0, -0.15, 0], 9.4],
  ['journey', 0, TRY_POSITION, [0, -0.2, 0], 8],
  ['pilot-1', 0, [1.7, 1.2, -0.9], FRONT, 0],
  ['close-1', 0.58, [1.52, -2.13, 0], FRONT, 0],
  ['close-2', 0, [1.5, -1.59, 0], [0, -0.35, 0], S],
])

const POINTS = 2400

export default function Actors() {
  const box = useModel('national-biryani-box')
  const bottle = useModel('drizzl-bottle')
  const shelf = useModel('retail-shelf')
  const bottlePath = useMemo(() => bottleKeys(shelfSlot(shelf).multiplyScalar(SHELF_SCALE)
    .applyAxisAngle(new THREE.Vector3(0, 1, 0), SHELF_YAW).add(new THREE.Vector3(...SHELF_POSITION))), [shelf])
  const sachet = useModel('drizzl-trial-sachet')
  const props = [useModel('props-red-chilli'), useModel('props-green-chilli'), useModel('props-lime-slice')]
  const labels = useTexture(FLAVOURS.map((f) => `/textures/drizzl/${f.key}-label.webp`))
  const sleeves = useTexture(FLAVOURS.map((f) => `/textures/drizzl/${f.key}-sleeve.webp`))
  useMemo(() => [...labels, ...sleeves].forEach((t) => {
    t.flipY = false // glTF UV convention
    t.colorSpace = THREE.SRGBColorSpace
    t.anisotropy = 8
  }), [labels, sleeves])

  const r = { box: useRef(), bottle: useRef(), sachet: useRef(), props: useRef(), beam: useRef(), glow: useRef(), drizzle: useRef(), points: useRef() }
  const mem = useRef({ flavour: -1, spin: 0, spun: 0 })

  const parts = useMemo(() => {
    const mats = (root, name) => {
      const out = []
      root.getObjectByName(name)?.traverse((o) => o.isMesh && out.push(o.material))
      return out
    }
    const boxMats = []
    box.traverse((o) => o.isMesh && boxMats.push(o.material))
    return { lid: box.getObjectByName('Lid'), boxMats, label: mats(bottle, 'Label'), sleeve: [...mats(bottle, 'NeckSleeve'), ...mats(bottle, 'Cap')], sauce: mats(bottle, 'Sauce') }
  }, [box, bottle])

  // Chillies and limes that burst out at the reveal and orbit the bottle.
  const scatter = useMemo(() => {
    const rnd = mulberry32(7)
    return Array.from({ length: 9 }, (_, i) => ({
      kind: i % 3,
      angle: rnd() * Math.PI * 2,
      radius: 1.05 + rnd() * 0.62,
      height: -1.05 + rnd() * 2.25,
      speed: (0.15 + rnd() * 0.25) * (rnd() < 0.5 ? -1 : 1),
      spin: new THREE.Vector3(rnd(), rnd(), rnd()).multiplyScalar(1.5),
      size: 5 + rnd() * 3,
      delay: rnd() * 0.25,
    }))
  }, [])

  // Research data: a swirling cloud that streams into the box, then rises into the bottle's shape.
  const data = useMemo(() => {
    const rnd = mulberry32(3)
    const glass = bottle.getObjectByName('Glass')
    let mesh
    glass?.traverse((o) => { if (!mesh && o.isMesh) mesh = o })
    const sampler = mesh ? new MeshSurfaceSampler(mesh).build() : null
    const p = new THREE.Vector3()
    const target = new Float32Array(POINTS * 3)
    const cloud = new Float32Array(POINTS * 4) // radius, angle, height, delay
    const colors = new Float32Array(POINTS * 3)
    const palette = ['#7ed6b6', '#f2a33a', '#ffe7b0', '#ffffff', '#ff6a3d'].map((c) => new THREE.Color(c))
    for (let i = 0; i < POINTS; i++) {
      if (sampler) sampler.sample(p)
      else p.set((rnd() - 0.5) * 0.05, rnd() * 0.2, (rnd() - 0.5) * 0.05)
      p.multiplyScalar(BOTTLE_AT_BIRTH.scale).add(BOTTLE_AT_BIRTH.pos)
      target.set([p.x, p.y, p.z], i * 3)
      cloud.set([0.52 + Math.pow(rnd(), 0.6) * 0.45, rnd() * Math.PI * 2, (rnd() - 0.5) * 1.9, rnd() * 0.35], i * 4)
      palette[i % palette.length].toArray(colors, i * 3)
    }
    const geo = new THREE.BufferGeometry()
    geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(POINTS * 3), 3))
    geo.setAttribute('color', new THREE.BufferAttribute(colors, 3))
    const dot = document.createElement('canvas')
    dot.width = dot.height = 64
    const g = dot.getContext('2d')
    const grad = g.createRadialGradient(32, 32, 0, 32, 32, 32)
    grad.addColorStop(0, 'rgba(255,255,255,1)')
    grad.addColorStop(0.4, 'rgba(255,255,255,0.6)')
    grad.addColorStop(1, 'rgba(255,255,255,0)')
    g.fillStyle = grad
    g.fillRect(0, 0, 64, 64)
    return { geo, target, cloud, sprite: new THREE.CanvasTexture(dot) }
  }, [bottle])

  const drizzleGeo = useMemo(() => {
    const pts = Array.from({ length: 80 }, (_, i) => {
      const t = i / 79
      const a = t * Math.PI * 3
      const rr = 0.034 + Math.sin(t * Math.PI) * 0.007
      return new THREE.Vector3(Math.cos(a) * rr, 0.22 - t * 0.17, Math.sin(a) * rr)
    })
    return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 120, 0.0017, 8)
  }, [])

  const beamFade = useMemo(() => {
    const t = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255, 90, 90, 90, 255, 0, 0, 0, 255]), 1, 3)
    t.magFilter = THREE.LinearFilter
    t.needsUpdate = true
    return t
  }, [])
  const colours = useMemo(() => ({ grey: new THREE.Color('#7f7a74'), white: new THREE.Color('#fff'), tmp: new THREE.Color(), mouth: new THREE.Vector3() }), [])

  useFrame((_, dt) => {
    const { s, t } = tl
    const m = mem.current
    const B = BORN

    // Box: hero, greyed for the challenge, rises and opens for the reveal, returns for the close.
    const bx = r.box.current
    applyKeys(bx, BOX_KEYS, s)
    bx.rotation.y += Math.sin(t * 0.5) * 0.06
    bx.visible = bx.scale.x > 0.01
    const C = at('chal-1')
    const dull = seg(s, C - 0.5, C) * (1 - seg(s, C + 0.2, C + 0.6))
    parts.boxMats.forEach((mat) => mat.color.copy(colours.white).lerp(colours.grey, dull))
    if (parts.lid) parts.lid.rotation.x = -seg(s, B - 0.62, B - 0.42) * 1.95 * (s < B + 1 ? 1 : 0)

    const glow = seg(s, B - 0.6, B - 0.45) - 0.6 * seg(s, B - 0.25, B) - 0.4 * seg(s, B, B + 0.4)
    r.glow.current.intensity = glow * 16
    r.beam.current.material.opacity = glow * 0.27
    r.beam.current.visible = glow > 0.001
    colours.mouth.set(0, 0.13 * bx.scale.x * Math.cos(bx.rotation.x), 0.13 * bx.scale.x * Math.sin(bx.rotation.x)).add(bx.position)
    r.beam.current.position.copy(colours.mouth).add({ x: 0, y: 2.25, z: 0 })
    r.glow.current.position.copy(colours.mouth).add({ x: 0, y: 0.2, z: 0.3 })

    // Data points: cloud through the research chapters, then into the box, then into the bottle.
    const cloudIn = seg(s, at('res-1') - 0.9, at('res-1'))
    const aside = seg(s, at('res-1'), at('res-2')) * (1 - seg(s, at('res-2'), at('test-1')))
    const cloudRadius = cloudIn * (1 - 0.53 * aside)
    const toMouth = seg(s, B - 0.6, B - 0.38)
    const toBottle = seg(s, B - 0.38, B - 0.14)
    const fade = seg(s, B - 0.14, B - 0.02)
    const pts = r.points.current
    pts.visible = cloudIn > 0.001 && fade < 0.999
    if (pts.visible) {
      const pos = data.geo.attributes.position.array
      for (let i = 0; i < POINTS; i++) {
        const [rad, ang, h, d] = data.cloud.subarray(i * 4, i * 4 + 4)
        const a = ang + t * (0.25 / rad)
        let x = Math.max(1.0, bx.position.x + Math.cos(a) * rad * cloudRadius)
        let y = bx.position.y + bx.scale.x * 0.085 + h * cloudRadius + Math.sin(t * 0.7 + ang * 3) * 0.08
        let z = bx.position.z - 0.2 + Math.sin(a) * rad * 0.75 * cloudRadius
        const q1 = clamp01((toMouth - d) / (1 - d))
        x = lerp(x, colours.mouth.x, q1)
        y = lerp(y, colours.mouth.y, q1)
        z = lerp(z, colours.mouth.z, q1)
        const q2 = clamp01((toBottle - d * 0.5) / (1 - d * 0.5))
        pos[i * 3] = lerp(x, data.target[i * 3], q2)
        pos[i * 3 + 1] = lerp(y, data.target[i * 3 + 1], q2)
        pos[i * 3 + 2] = lerp(z, data.target[i * 3 + 2], q2)
      }
      data.geo.attributes.position.needsUpdate = true
      pts.material.size = 0.07 * (1 - fade) * (1 - 0.4 * toMouth + 0.4 * toBottle)
    }

    // Bottle: materialises from the points, then leads the Drizz'l chapters and the close.
    const b = r.bottle.current
    applyKeys(b, bottlePath, s)
    const born = s < B ? seg(s, B - 0.16, B - 0.02) : 1
    b.scale.multiplyScalar(born)
    b.visible = b.scale.x > 0.01
    const flavourStop = at('born-2')
    if (tl.flavour !== m.flavour) {
      if (m.flavour >= 0 && Math.round(s) === flavourStop) m.spin += Math.PI * 2
      m.flavour = tl.flavour
      parts.label.forEach((mat) => ((mat.map = labels[m.flavour]), (mat.needsUpdate = true)))
      parts.sleeve.forEach((mat) => ((mat.map = sleeves[m.flavour]), (mat.needsUpdate = true)))
    }
    m.spun = THREE.MathUtils.damp(m.spun, m.spin, 3, dt)
    const spinWeight = seg(s, flavourStop - 0.35, flavourStop) * (1 - seg(s, flavourStop, flavourStop + 0.55))
    b.rotation.y += m.spun + Math.sin(t * 0.6) * 0.2 * spinWeight
    parts.sauce.forEach((mat) => mat.color.lerp(colours.tmp.set(FLAVOURS[m.flavour].sauce), 1 - Math.exp(-dt * 6)))

    const dr = seg(s, B - 0.12, B) * (1 - seg(s, B + 0.3, B + 0.75))
    r.drizzle.current.visible = dr > 0.001
    drizzleGeo.setDrawRange(0, Math.floor((drizzleGeo.index.count * dr) / 3) * 3)
    r.drizzle.current.material.color.copy(parts.sauce[0]?.color ?? colours.white)

    const burst = seg(s, B - 0.12, B + 0.1)
    const gone = seg(s, at('launch-1'), at('launch-2') - 0.18)
    r.props.current.children.forEach((o, i) => {
      const p = scatter[i]
      const q = clamp01((burst - p.delay) / (1 - p.delay)) * (1 - gone)
      o.visible = q > 0.001
      if (!o.visible) return
      const a = p.angle + t * p.speed
      const rr = p.radius * q + gone * 4
      o.position.set(b.position.x + Math.cos(a) * rr * 0.7, lerp(-1.2, p.height, q), b.position.z - 0.53 - Math.abs(Math.sin(a) * rr))
      o.rotation.set(p.spin.x * t, p.spin.y * t, p.spin.z * t)
      o.scale.setScalar(p.size * q)
    })

    applyKeys(r.sachet.current, SACHET_KEYS, s)
    r.sachet.current.visible = r.sachet.current.scale.x > 0.01
  })

  return (
    <>
      <pointLight ref={r.glow} color="#ffd27a" distance={8} decay={1.5} intensity={0} />
      <group ref={r.box}><primitive object={box} /></group>
      <mesh ref={r.beam}>
        <cylinderGeometry args={[1.4, 0.55, 4.5, 48, 1, true]} />
        <meshBasicMaterial color="#ffe1a0" alphaMap={beamFade} transparent opacity={0} depthWrite={false} blending={THREE.AdditiveBlending} side={THREE.DoubleSide} />
      </mesh>
      <points ref={r.points} geometry={data.geo} frustumCulled={false}>
        <pointsMaterial map={data.sprite} vertexColors size={0.05} sizeAttenuation transparent depthWrite={false} blending={THREE.AdditiveBlending} toneMapped={false} />
      </points>
      <group ref={r.bottle}>
        <primitive object={bottle} />
        <mesh ref={r.drizzle} geometry={drizzleGeo}>
          <meshPhysicalMaterial roughness={0.15} clearcoat={1} clearcoatRoughness={0.1} />
        </mesh>
      </group>
      <group ref={r.props}>
        {scatter.map((p, i) => <Clone key={i} object={props[p.kind]} />)}
      </group>
      <group ref={r.sachet}><primitive object={sachet} /></group>
    </>
  )
}
