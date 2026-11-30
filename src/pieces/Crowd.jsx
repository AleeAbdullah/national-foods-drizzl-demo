import { useMemo, useRef } from 'react'
import * as THREE from 'three'
import { at } from '../content.js'
import { seg, mulberry32 } from '../timeline.js'
import { Stage, Label } from './kit.jsx'

// 100 people; the 60 born after 1996 light up in Drizz'l mint and step forward.
export default function Crowd() {
  const bodies = useRef()
  const people = useMemo(() => {
    const rnd = mulberry32(60)
    const order = Array.from({ length: 100 }, (_, i) => i).sort(() => rnd() - 0.5)
    const young = new Set(order.slice(0, 60))
    return Array.from({ length: 100 }, (_, i) => ({ x: (i % 10) - 4.5, z: Math.floor(i / 10) - 4.5, young: young.has(i), d: rnd() }))
  }, [])
  const tmp = useMemo(() => ({ m: new THREE.Matrix4(), c: new THREE.Color(), grey: new THREE.Color('#9b948c'), mint: new THREE.Color('#5ff0c0') }), [])

  const onFrame = (w, s, t) => {
    const c = at('chal-2')
    const mesh = bodies.current
    people.forEach((p, i) => {
      const lit = p.young ? seg(s, c - 0.5 + p.d * 0.4, c - 0.2 + p.d * 0.4) : 0
      tmp.m.makeTranslation(p.x * 0.3, 0.15 + lit * 0.12 + Math.sin(t * 2 + i) * 0.01 * lit, p.z * 0.3)
      mesh.setMatrixAt(i, tmp.m)
      mesh.setColorAt(i, tmp.c.copy(tmp.grey).lerp(tmp.mint, lit))
    })
    mesh.instanceMatrix.needsUpdate = true
    mesh.instanceColor.needsUpdate = true
  }

  return (
    <Stage from="chal-2" position={[1.6, -0.7, -0.6]} onFrame={onFrame}>
      <group rotation={[0.45, -0.5, 0]}>
        <instancedMesh ref={bodies} args={[null, null, 100]}>
          <capsuleGeometry args={[0.07, 0.16, 6, 12]} />
          <meshStandardMaterial roughness={0.4} emissive="#1d7a5c" emissiveIntensity={0.25} />
        </instancedMesh>
        <Label position={[0, 0.9, -1.6]} size={0.5} color="#5ff0c0">60%</Label>
        <Label position={[0, 0.5, -1.6]} size={0.12} plain>born after 1996</Label>
      </group>
    </Stage>
  )
}
