import { useMemo, useRef } from 'react'
import { Clone } from '@react-three/drei'
import * as THREE from 'three'
import { at } from '../content.js'
import { seg, lerp, useModel, localPos } from '../timeline.js'
import { Stage } from './kit.jsx'

// A crowded supermarket shelf. Drizz'l hovers looking for space, then drops into the one free slot.
const K = 2.0 // shelf is 1.6 m tall

export default function Shelf() {
  const shelf = useModel('retail-shelf')
  const bottle = useModel('drizzl-bottle')
  const drop = useRef()
  const light = useRef()
  const slot = useMemo(() => localPos(shelf, 'DrizzlSlot', new THREE.Vector3(0, 1.19, 0.13)), [shelf])

  const onFrame = (w, s, t) => {
    const c = at('comp-2')
    const land = seg(s, c - 0.5, c - 0.1)
    const b = drop.current
    // Hovering in front of the shelf, then settling into the slot.
    b.position.set(lerp(slot.x + 0.28, slot.x, land), lerp(slot.y + 0.04 + Math.sin(t * 1.4) * 0.02, slot.y, land), lerp(slot.z + 0.4, slot.z, land))
    b.rotation.set(0, lerp(-0.5 + Math.sin(t * 0.7) * 0.2, 0, land), lerp(0.12, 0, land))
    light.current.intensity = land * 1.5
  }

  return (
    <Stage ranges={[['mkt-2'], ['comp-2']]} position={[1.45, -1.85, -0.6]} onFrame={onFrame}>
      <group scale={K} rotation={[0, -0.28, 0]}>
        <primitive object={shelf} />
        <group ref={drop}><Clone object={bottle} scale={1.35} /></group>
        <pointLight ref={light} position={[slot.x, slot.y + 0.18, slot.z + 0.3]} color="#7ef0c8" distance={1.2} intensity={0} />
      </group>
    </Stage>
  )
}
