import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { useTexture, Clone } from '@react-three/drei'
import { MeshSurfaceSampler } from 'three/examples/jsm/math/MeshSurfaceSampler.js'
import * as THREE from 'three'
import { at, FLAVOURS } from '../content.js'
import { tl, S, seg, clamp01, lerp, keys, applyKeys, useModel, mulberry32 } from '../timeline.js'

// The recurring cast: the Biryani box (heritage), the Drizz'l bottle (innovation), and the
// research data that pours into the box and becomes the bottle at the reveal.
const BORN = at('born-1')
const BOTTLE_AT_BIRTH = { pos: new THREE.Vector3(1.3, -1.25, 0), scale: S * 0.8 }

const BOX_KEYS = keys([
  ['hero', 0, [1.5, -1.0, 0], [0.12, -0.55, 0], S],
  ['hero', 0.6, [1.5, -6.5, 0], [0.12, 0.3, 0], S],
  ['chal-1', -0.6, [1.6, -6.5, -0.4], [0.08, -0.6, 0], S],
  ['chal-1', 0, [1.6, -1.1, -0.4], [0.08, -0.25, 0], S],
  ['chal-1', 0.6, [1.6, -6.5, -0.4], [0.08, 0.2, 0], S],
  ['born-1', -0.95, [1.3, -6.5, 0], [0.5, 0, 0], S],
  ['born-1', -0.65, [1.3, -1.6, 0], [0.5, 0, 0], S],
  ['born-1', -0.4, [1.3, -2.2, 0], [0.5, 0, 0], S],
  ['born-1', 0, [1.3, -2.6, 0], [0.5, 0.1, 0], S],
  ['born-1', 0.5, [1.3, -6.5, 0], [0.5, 0.6, 0], S],
  ['close-1', 0.4, [-1.6, -6.5, 0], [0.1, 0.5, 0], S * 0.85],
  ['close-2', 0, [-1.6, -1.9, 0], [0.1, 0.5, 0], S * 0.85],
])
const BOTTLE_KEYS = keys([
  ['born-1', -0.4, BOTTLE_AT_BIRTH.pos.toArray(), [0, 0, 0], BOTTLE_AT_BIRTH.scale],
  ['born-1', 0, BOTTLE_AT_BIRTH.pos.toArray(), [0, 0, 0], BOTTLE_AT_BIRTH.scale],
  ['born-2', 0, [1.3, -1.5, 0], [0, 0, 0], S],
  ['launch-1', 0, [1.45, -1.45, -0.3], [0, 0, 0], S * 0.9],
  ['launch-2', 0, [1.6, -1.4, -0.3], [0, 0, 0], S * 0.9],
  ['mkt-1', 0, [0.9, -1.4, 0], [0, 0, 0], S * 0.85],
  ['mkt-1', 0.6, [0.9, 6.5, 0], [0, 0, 0], S * 0.85],
  ['close-1', 0.4, [0, 6.5, 0], [0, 0, 0], S * 0.7],
  ['close-2', 0, [0, -1.9, 0], [0, Math.PI * 2, 0], S * 0.7],
])
const POUCH_KEYS = keys([
  ['mkt-1', -0.6, [4.5, -1.35, -0.1], [0, -1, 0.3], S * 0.8],
  ['mkt-1', 0, [2.35, -1.35, -0.1], [0, -0.35, 0], S * 0.8],
  ['mkt-1', 0.6, [2.35, 6.5, -0.1], [0, 0.3, 0], S * 0.8],
])
const SACHET_KEYS = keys([
  ['close-1', 0.4, [1.6, 6.5, 0], [0, -0.4, 0], S],
  ['close-2', 0, [1.6, -1.85, 0], [0, -0.45, 0], S],
])

const POINTS = 2400

export default function Actors() {
  const box = useModel('national-biryani-box')
  const bottle = useModel('drizzl-bottle')
  const pouch = useModel('drizzl-bbq-pouch')
  const sachet = useModel('drizzl-trial-sachet')
  const props = [useModel('props-red-chilli'), useModel('props-green-chilli'), useModel('props-lime-slice')]
  const labels = useTexture(FLAVOURS.map((f) => `/textures/drizzl/${f.key}-label.webp`))
  const sleeves = useTexture(FLAVOURS.map((f) => `/textures/drizzl/${f.key}-sleeve.webp`))
  useMemo(() => [...labels, ...sleeves].forEach((t) => {
    t.flipY = false // glTF UV convention
    t.colorSpace = THREE.SRGBColorSpace
    t.anisotropy = 8
  }), [labels, sleeves])

  const r = { box: useRef(), bottle: useRef(), form: useRef(), pouch: useRef(), sachet: useRef(), props: useRef(), beam: useRef(), glow: useRef(), drizzle: useRef(), points: useRef() }
  const mem = useRef({ flavour: 0, spin: 0, spun: 0 })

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
    return Array.from({ length: 26 }, (_, i) => ({
      kind: i % 13 < 6 ? 0 : i % 13 < 9 ? 1 : 2,
      angle: rnd() * Math.PI * 2,
      radius: 0.9 + rnd() * 0.9,
      height: -1.3 + rnd() * 3.2,
      speed: (0.15 + rnd() * 0.25) * (rnd() < 0.5 ? -1 : 1),
      spin: new THREE.Vector3(rnd(), rnd(), rnd()).multiplyScalar(1.5),
      size: 7 + rnd() * 4,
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
      cloud.set([1.1 + Math.pow(rnd(), 0.6) * 1.4, rnd() * Math.PI * 2, (rnd() - 0.5) * 2.4, rnd() * 0.35], i * 4)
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
      const a = t * Math.PI * 5
      const rr = 0.05 + Math.sin(t * Math.PI) * 0.025
      return new THREE.Vector3(Math.cos(a) * rr, 0.26 - t * 0.24, Math.sin(a) * rr)
    })
    return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 300, 0.0035, 12)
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
    bx.visible = bx.position.y > -5.5
    const C = at('chal-1')
    const dull = seg(s, C - 0.5, C) * (1 - seg(s, C + 0.2, C + 0.6))
    parts.boxMats.forEach((mat) => mat.color.copy(colours.white).lerp(colours.grey, dull))
    if (parts.lid) parts.lid.rotation.x = -seg(s, B - 0.62, B - 0.42) * 1.95 * (s < B + 1 ? 1 : 0)

    const glow = seg(s, B - 0.6, B - 0.45) - 0.6 * seg(s, B - 0.25, B) - 0.4 * seg(s, B, B + 0.4)
    r.glow.current.intensity = glow * 25
    r.beam.current.material.opacity = glow * 0.45
    r.beam.current.visible = glow > 0.001
    colours.mouth.set(0, 0.13 * S * Math.cos(bx.rotation.x), 0.13 * S * Math.sin(bx.rotation.x)).add(bx.position)
    r.beam.current.position.copy(colours.mouth).add({ x: 0, y: 2.25, z: 0 })
    r.glow.current.position.copy(colours.mouth).add({ x: 0, y: 0.2, z: 0.3 })

    // Data points: cloud through the research chapters, then into the box, then into the bottle.
    const cloudIn = seg(s, at('res-1') - 0.7, at('res-1'))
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
        let x = 1.4 + Math.cos(a) * rad * cloudIn
        let y = h * cloudIn + Math.sin(t * 0.7 + ang * 3) * 0.08
        let z = -0.6 + Math.sin(a) * rad * 0.6 * cloudIn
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
    applyKeys(b, BOTTLE_KEYS, s)
    const born = s < B ? seg(s, B - 0.16, B - 0.02) : 1
    b.scale.multiplyScalar(born)
    b.visible = born > 0.001 && b.position.y < 6 && s > B - 0.2
    if (tl.flavour !== m.flavour) {
      m.flavour = tl.flavour
      m.spin += Math.PI * 2 // each flavour change is one full turn, landing label-first
      parts.label.forEach((mat) => ((mat.map = labels[m.flavour]), (mat.needsUpdate = true)))
      parts.sleeve.forEach((mat) => ((mat.map = sleeves[m.flavour]), (mat.needsUpdate = true)))
    }
    m.spun = THREE.MathUtils.damp(m.spun, m.spin, 3, dt)
    b.rotation.y += m.spun + (s > B ? Math.sin(t * 0.6) * 0.45 : 0)
    b.rotation.z = Math.sin(t * 0.8) * 0.03
    parts.sauce.forEach((mat) => mat.color.lerp(colours.tmp.set(FLAVOURS[m.flavour].sauce), 1 - Math.exp(-dt * 6)))

    const dr = seg(s, B - 0.12, B) * (1 - seg(s, B + 0.3, B + 0.75))
    r.drizzle.current.visible = dr > 0.001
    drizzleGeo.setDrawRange(0, Math.floor((drizzleGeo.index.count * dr) / 3) * 3)
    r.drizzle.current.material.color.copy(parts.sauce[0]?.color ?? colours.white)

    const burst = seg(s, B - 0.12, B + 0.1)
    const gone = seg(s, at('launch-2') - 0.6, at('launch-2') - 0.2)
    r.props.current.children.forEach((o, i) => {
      const p = scatter[i]
      const q = clamp01((burst - p.delay) / (1 - p.delay)) * (1 - gone)
      o.visible = q > 0.001
      if (!o.visible) return
      const a = p.angle + t * p.speed
      const rr = p.radius * q + gone * 4
      o.position.set(b.position.x + Math.cos(a) * rr * 0.7, lerp(-1.2, p.height, q), b.position.z + Math.sin(a) * rr) // narrow in x to stay clear of the text
      o.rotation.set(p.spin.x * t, p.spin.y * t, p.spin.z * t)
      o.scale.setScalar(p.size * q)
    })

    applyKeys(r.pouch.current, POUCH_KEYS, s)
    r.pouch.current.visible = r.pouch.current.position.y < 6 && s > at('mkt-1') - 0.6 && s < at('mkt-1') + 0.6
    r.pouch.current.position.y += Math.sin(t * 1.1) * 0.04
    applyKeys(r.sachet.current, SACHET_KEYS, s)
    r.sachet.current.visible = s > at('close-1') + 0.4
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
      <group ref={r.pouch}><primitive object={pouch} /></group>
      <group ref={r.sachet}><Clone object={sachet} /></group>
    </>
  )
}
