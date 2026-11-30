import { useMemo, useRef } from 'react'
import * as THREE from 'three'
import { at } from '../content.js'
import { seg } from '../timeline.js'
import { Stage, Label } from './kit.jsx'

// A glowing timeline that recedes into the distance, one milestone lighting up at a time.
const MILESTONES = [
  ['1970', 'Founded in Karachi', [0.9, -0.9, 1.2]],
  ['1988', 'Public limited company', [1.5, -0.35, 0]],
  ['2012', 'Dubai branch opens', [2.1, 0.25, -1.1]],
  ['2017', '60% of A-1, Canada', [2.7, 0.8, -2.1]],
  ['2025', 'A-1 stake mostly sold', [3.3, 1.35, -3.1]],
]

export default function History() {
  const nodes = useRef([])
  const path = useMemo(() => {
    const pts = MILESTONES.map(([, , p]) => new THREE.Vector3(...p))
    pts.unshift(new THREE.Vector3(0.3, -1.4, 2.2))
    pts.push(new THREE.Vector3(3.8, 1.8, -4.2))
    return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 240, 0.018, 8)
  }, [])
  const ribbon = useRef()

  const onFrame = (w, s, t) => {
    const h1 = at('hist-1')
    const h2 = at('hist-2')
    ribbon.current.geometry.setDrawRange(0, Math.floor((path.index.count * (0.25 + 0.75 * seg(s, h2 - 0.8, h2)) * w) / 3) * 3)
    nodes.current.forEach((g, i) => {
      const lit = i === 0 ? seg(s, h1 - 0.5, h1) : seg(s, h2 - 0.7 + i * 0.1, h2 - 0.35 + i * 0.1)
      g.scale.setScalar(0.35 + 0.65 * lit)
      g.children[0].material.emissiveIntensity = 0.3 + lit * 2.2
      g.position.y = MILESTONES[i][2][1] + Math.sin(t * 0.8 + i) * 0.04
    })
  }

  return (
    <Stage from="hist-1" to="hist-2" onFrame={onFrame}>
      <mesh ref={ribbon} geometry={path}>
        <meshStandardMaterial color="#ffd27a" emissive="#ffb347" emissiveIntensity={1.4} toneMapped={false} />
      </mesh>
      {MILESTONES.map(([year, text, p], i) => (
        <group key={year} position={p} ref={(g) => (nodes.current[i] = g)}>
          <mesh>
            <sphereGeometry args={[0.09, 32, 16]} />
            <meshStandardMaterial color="#fff1d6" emissive="#ffc46b" emissiveIntensity={1} toneMapped={false} />
          </mesh>
          <Label position={[0.18, 0.2, 0]} anchorX="left" size={0.34}>{year}</Label>
          <Label position={[0.2, -0.06, 0]} anchorX="left" size={0.11} plain fillOpacity={0.85}>{text}</Label>
        </group>
      ))}
    </Stage>
  )
}
