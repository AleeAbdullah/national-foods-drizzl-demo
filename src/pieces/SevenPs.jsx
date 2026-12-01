import { useMemo, useRef } from 'react'
import { useFrame, createPortal } from '@react-three/fiber'
import { Clone, useTexture } from '@react-three/drei'
import * as THREE from 'three'
import { at } from '../content.js'
import { tl, seg, lerp, useModel, mulberry32, localPos } from '../timeline.js'
import { Stage, Label } from './kit.jsx'

// The 7Ps turntable: one sector per P, turning one face toward the room per chapter.
const T = 2.0 // turntable is 1.6 m across
const ORDER = [['p-product'], ['p-price'], ['p-place-1', 'p-place-2'], ['p-promo-1', 'p-promo-2'], ['p-people'], ['p-process'], ['p-evidence']]
const LAUNCH_CITIES = ['Karachi', 'Lahore', 'Islamabad_City']
const FACTORIES = ['PortQasim', 'Nooriabad', 'Faisalabad']
const POSTERS = ['drizzl', 'mayo', 'recipe']

function sectorFor(s) {
  // Fractional sector index along the 7Ps stops, so the stage turns during each glide.
  const marks = ORDER.flatMap((ids, i) => ids.map((id) => [at(id), i]))
  if (s <= marks[0][0]) return 0
  for (let k = 0; k < marks.length - 1; k++) {
    const [a, ia] = marks[k]
    const [b, ib] = marks[k + 1]
    if (s <= b) return lerp(ia, ib, seg(s, a, b))
  }
  return marks[marks.length - 1][1]
}

export default function SevenPs() {
  const stage = useModel('turntable-7p')
  const scale = useModel('balance-scale')
  const map = useModel('pakistan-map')
  const board = useModel('billboard')
  const award = useModel('silver-award')
  const silver = useMemo(() => {
    const model = award.clone()
    model.traverse((o) => {
      if (!o.isMesh) return
      o.material = o.material.clone()
      o.material.color.set('#e2e6ec')
      o.material.metalness = 0.25
      o.material.roughness = 0.31
    })
    return model
  }, [award])
  const phone = useModel('phone')
  const box = useModel('national-biryani-box')
  const bottle = useModel('drizzl-bottle')
  const family = [useModel('national-ketchup-pouch'), useModel('national-mayo-pouch'), useModel('national-mixed-pickle-jar'), useModel('national-mango-custard-box'), useModel('drizzl-bbq-pouch')]
  const posters = useTexture(POSTERS.map((p) => `/textures/billboard/${p}.webp`))
  useMemo(() => posters.forEach((t) => ((t.flipY = false), (t.colorSpace = THREE.SRGBColorSpace))), [posters])

  const spin = useRef()
  const props = useRef([])
  const mapRef = useRef()
  const mem = useRef({ poster: -1 })
  const tags = useRef([])

  const layout = useMemo(() => {
    const slots = Array.from({ length: 7 }, (_, i) => localPos(stage, `P${i + 1}`, new THREE.Vector3(Math.sin((i * 2 * Math.PI) / 7) * 0.5, 0.12, Math.cos((i * 2 * Math.PI) / 7) * 0.5)))
    const angles = slots.map((p) => Math.atan2(p.x, p.z))
    const city = (n) => map.getObjectByName(n) && localPos(map, n)
    const cities = [...LAUNCH_CITIES.map((n) => [city(n), '#3fd0a0']), ...FACTORIES.map((n) => [city(n), '#ffd27a'])].filter(([p]) => p)
    const beam = scale.getObjectByName('Beam')
    const pans = ['PanLeft', 'PanRight'].map((n) => scale.getObjectByName(n))
    const panHome = pans.map((p) => p && p.position.clone())
    const poster = board.getObjectByName('Poster')
    let posterMesh
    poster?.traverse((o) => { if (!posterMesh && o.isMesh) posterMesh = o })
    const provinces = ['Punjab', 'Sindh', 'KhyberPakhtunkhwa', 'Balochistan', 'GilgitBaltistan', 'AzadKashmir', 'Islamabad'].map((n) => map.getObjectByName(n)).filter(Boolean)
    return { slots, angles, cities, beam, pans, panHome, posterMesh, provinces }
  }, [stage, map, scale, board])

  // Bottle on the left pan (Drizz'l), plain jar on the right (a comparable local sauce).
  const slotsOnPans = useMemo(() => ['LeftSlot', 'RightSlot'].map((n) => scale.getObjectByName(n)), [scale])
  const crew = useMemo(() => {
    const rnd = mulberry32(936)
    return Array.from({ length: 20 }, () => [(rnd() - 0.5) * 0.21, (rnd() - 0.5) * 0.16, rnd() < 0.3])
  }, [])

  useFrame(() => {
    const { s, t } = tl
    if (!spin.current) return
    const k = sectorFor(s)
    const i0 = Math.floor(k)
    const i1 = Math.min(6, i0 + 1)
    // Turn the shortest way from one sector to the next.
    let a0 = layout.angles[i0]
    let a1 = layout.angles[i1]
    if (a1 - a0 > Math.PI) a1 -= Math.PI * 2
    if (a0 - a1 > Math.PI) a1 += Math.PI * 2
    spin.current.rotation.y = -lerp(a0, a1, k - i0)
    props.current.forEach((g, i) => {
      if (!g) return
      const focus = Math.max(0, 1 - Math.abs(k - i))
      g.scale.setScalar(0.6 + 0.9 * focus)
      g.rotation.y = layout.angles[i] // each prop faces the room when its sector is in front
      if (tags.current[i]) tags.current[i].fillOpacity = focus
      g.position.y = layout.slots[i].y + focus * 0.04 + Math.sin(t * 0.9 + i) * 0.008
    })

    // Price: the Drizz'l side sits slightly lower, about 5% dearer.
    if (layout.beam) {
      const tilt = Math.sin(t * 0.8) * 0.01 + 0.06
      layout.beam.rotation.z = tilt
      const half = 0.21
      layout.pans.forEach((p, j) => {
        if (!p || !layout.panHome[j]) return
        p.position.copy(layout.panHome[j])
        p.position.y += (j === 0 ? -1 : 1) * Math.sin(tilt) * half
      })
    }
    // Place: the map lifts off the turntable for the second Place stop.
    const lift = seg(s, at('p-place-2') - 0.6, at('p-place-2')) * (1 - seg(s, at('p-place-2') + 0.2, at('p-place-2') + 0.6))
    if (mapRef.current) {
      mapRef.current.position.y = lift * 0.075
      mapRef.current.scale.setScalar(0.38 + lift * 0.065)
      layout.provinces.forEach((m, j) => (m.position.y = lift * (0.01 + (j % 3) * 0.008)))
    }
    // Promotion: the billboard cycles through three campaigns.
    const poster = Math.floor(t / 2.8) % POSTERS.length
    if (layout.posterMesh && poster !== mem.current.poster) {
      mem.current.poster = poster
      layout.posterMesh.material.map = posters[poster]
      layout.posterMesh.material.needsUpdate = true
    }
  })

  const at3 = (i) => layout.slots[i].toArray()

  return (
    <Stage from="p-product" to="p-evidence" position={[1.45, -1.05, -1.3]}>
      <group rotation={[0.5, 0, 0]} scale={T}>
        <group ref={spin}>
          <primitive object={stage} />

          <group position={at3(0)} ref={(g) => (props.current[0] = g)}>
            {family.map((m, j) => <Clone key={j} object={m} scale={1.25} position={[(j - 2) * 0.1, 0, (j % 2) * 0.05]} />)}
          </group>

          <group position={at3(1)} ref={(g) => (props.current[1] = g)}>
            <group scale={0.8}>
              <primitive object={scale} />
              {slotsOnPans[0] && createPortal(<Clone object={bottle} />, slotsOnPans[0])}
              {slotsOnPans[1] && createPortal(
                <mesh position={[0, 0.06, 0]}>
                  <cylinderGeometry args={[0.035, 0.035, 0.12, 32]} />
                  <meshStandardMaterial color="#c9b9a4" roughness={0.5} />
                </mesh>, slotsOnPans[1])}
            </group>
            <Label ref={(l) => (tags.current[1] = l)} position={[0, 0.48, 0]} size={0.032}>PKR 171 vs 164 per 100g</Label>
          </group>

          <group position={at3(2)} ref={(g) => (props.current[2] = g)}>
            <group ref={mapRef} scale={0.38}>
              <primitive object={map} />
              {layout.cities.map(([p, colour], j) => (
                <mesh key={j} position={[p.x, p.y + 0.04, p.z]}>
                  <sphereGeometry args={[0.018, 16, 8]} />
                  <meshStandardMaterial color={colour} emissive={colour} emissiveIntensity={2} toneMapped={false} />
                </mesh>
              ))}
            </group>
          </group>

          <group position={at3(3)} ref={(g) => (props.current[3] = g)}>
            <Clone object={board} scale={0.065} position={[-0.05, 0, -0.05]} />
            <primitive object={silver} scale={0.9} position={[0.2, 0, 0.12]} />
          </group>

          <group position={at3(4)} ref={(g) => (props.current[4] = g)}>
            {crew.map(([x, z, red], j) => (
              <mesh key={j} position={[x, 0.04, z + 0.026]}>
                <capsuleGeometry args={[0.013, 0.037, 4, 8]} />
                <meshStandardMaterial color={red ? '#e3261b' : '#3fd0a0'} roughness={0.4} />
              </mesh>
            ))}
            <Label ref={(l) => (tags.current[4] = l)} position={[0, 0.23, 0.055]} size={0.07}>936</Label>
          </group>

          <group position={at3(5)} ref={(g) => (props.current[5] = g)}>
            <Clone object={phone} scale={1.6} rotation={[-0.15, 0, 0]} />
          </group>

          <group position={at3(6)} ref={(g) => (props.current[6] = g)}>
            <Clone object={box} scale={1.3} position={[0, 0, -0.06]} />
            {['Halal', 'BRCGS', 'FSSC\n22000', 'ISO'].map((name, j) => (
              <group key={name} position={[(j - 1.5) * 0.125, 0.09 + (j % 2) * 0.052, 0.16]} rotation={[-0.5, 0, 0]}>
                <mesh rotation={[Math.PI / 2, 0, 0]}>
                  <cylinderGeometry args={[0.058, 0.058, 0.01, 32]} />
                  <meshBasicMaterial color="#f5e3b2" toneMapped={false} />
                </mesh>
                <Label position={[0, 0, 0.007]} size={0.026} plain textAlign="center" lineHeight={1} color="#33200f">{name}</Label>
              </group>
            ))}
          </group>
        </group>
      </group>
    </Stage>
  )
}
