import { useMemo, useRef } from 'react'
import { Clone, RoundedBox } from '@react-three/drei'
import * as THREE from 'three'
import { at } from '../content.js'
import { seg, useModel, mulberry32 } from '../timeline.js'
import { Stage, Label } from './kit.jsx'

// The National family in an arc, tied together by one glowing band: the umbrella brand.
const PACKS = [
  ['national-ketchup-pouch', 'PKR 12bn+'],
  ['national-mayo-pouch', '+45% volume'],
  ['national-biryani-box', '9 new mixes'],
  ['national-mixed-pickle-jar', null],
  ['national-mango-custard-box', null],
  ['drizzl-bbq-pouch', null],
  ['drizzl-bottle', null],
]
const K = 5.5 // pack scale
const CENTRE = new THREE.Vector3(1.75, -1.3, -1.4)
const RADIUS = 1.7
const spot = (i) => {
  const a = THREE.MathUtils.degToRad(-65 + (130 * i) / (PACKS.length - 1))
  return [CENTRE.x + Math.sin(a) * RADIUS + (6 - i) * 0.045, CENTRE.y,
    CENTRE.z + Math.cos(a) * RADIUS * 0.55 - (i === 0 ? 0.35 : 0)]
}

export default function Family() {
  const models = PACKS.map(([name]) => useModel(name))
  const packs = useRef([])
  const tags = useRef([])
  const band = useRef()
  const grid = useRef()

  const bandGeo = useMemo(() => {
    const pts = PACKS.map((_, i) => new THREE.Vector3(...spot(i)).add(new THREE.Vector3(0, 1.6 + Math.sin((i / 6) * Math.PI) * 0.3, 0)))
    return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 160, 0.025, 8)
  }, [])

  // 25 launches in FY2026, popping into a grid behind the family.
  const launches = useMemo(() => {
    const rnd = mulberry32(25)
    const colours = ['#e3261b', '#f2a33a', '#7ed6b6', '#ffd27a', '#4a2d6e', '#ff6a3d', '#fff1dc']
    return Array.from({ length: 25 }, (_, i) => ({ x: (i % 5) - 2, y: Math.floor(i / 5), c: colours[Math.floor(rnd() * colours.length)], d: rnd() }))
  }, [])

  const onFrame = (w, s, t) => {
    const b1 = at('brand-1')
    const f1 = at('family-1')
    const f2 = at('family-2')
    packs.current.forEach((g, i) => {
      const q = seg(s, b1 - 0.7 + i * 0.05, b1 - 0.25 + i * 0.05)
      g.scale.setScalar(K * q)
      g.rotation.y = -THREE.MathUtils.degToRad(-65 + (130 * i) / 6) * 0.6 + Math.sin(t * 0.5 + i) * 0.08
    })
    band.current.geometry.setDrawRange(0, Math.floor((bandGeo.index.count * seg(s, b1 - 0.3, b1)) / 3) * 3)
    const tagOn = seg(s, f1 - 0.5, f1) * (1 - seg(s, f1 + 0.3, f1 + 0.7))
    tags.current.forEach((l) => l && (l.fillOpacity = tagOn))
    const g = grid.current
    g.visible = s > f2 - 0.8
    g.children.forEach((m, i) => m.scale.setScalar(seg(s, f2 - 0.7 + launches[i].d * 0.5, f2 - 0.4 + launches[i].d * 0.5)))
  }

  return (
    <Stage from="brand-1" to="family-2" onFrame={onFrame}>
      {PACKS.map(([name], i) => (
        <group key={name} position={spot(i)} ref={(g) => (packs.current[i] = g)}>
          <Clone object={models[i]} />
        </group>
      ))}
      {PACKS.map(([name, tag], i) => tag && (
        <Label key={name} ref={(l) => (tags.current[i] = l)} position={[0.84 + i * 0.7, -1.54 - (i % 2) * 0.19, 0.45]} size={0.112} fillOpacity={0}>{tag}</Label>
      ))}
      <mesh ref={(m) => (band.current = m)} geometry={bandGeo}>
        <meshStandardMaterial color="#ffd27a" emissive="#ff8a3d" emissiveIntensity={1.6} toneMapped={false} />
      </mesh>
      <group ref={grid} position={[1.75, 0.3, -3.4]}>
        {launches.map((l, i) => (
          <RoundedBox key={i} args={[0.42, 0.42, 0.42]} radius={0.06} position={[l.x * 0.55, l.y * 0.55, 0]}>
            <meshStandardMaterial color={l.c} roughness={0.35} emissive={l.c} emissiveIntensity={0.25} />
          </RoundedBox>
        ))}
      </group>
    </Stage>
  )
}
