import { useMemo, useRef } from 'react'
import * as THREE from 'three'
import { at } from '../content.js'
import { seg, useModel, localPos } from '../timeline.js'
import { Stage } from './kit.jsx'

export const SHELF_POSITION = [1.45, -1.75, -0.6]
export const SHELF_SCALE = 2
export const SHELF_YAW = -0.28
export const shelfSlot = (shelf) => localPos(shelf, 'DrizzlSlot', new THREE.Vector3(0, 1.186, 0.128))

export default function Shelf() {
  const shelf = useModel('retail-shelf')
  const light = useRef()
  const slot = useMemo(() => shelfSlot(shelf), [shelf])

  const onFrame = (_, s) => {
    const c = at('comp-2')
    light.current.intensity = seg(s, c - 0.2, c) * 1.5
  }

  return (
    <Stage ranges={[['mkt-2'], ['comp-2']]} position={SHELF_POSITION} onFrame={onFrame}>
      <group scale={SHELF_SCALE} rotation-y={SHELF_YAW}>
        <primitive object={shelf} />
        <pointLight ref={light} position={[slot.x, slot.y + 0.18, slot.z + 0.3]} color="#7ef0c8" distance={1.2} intensity={0} />
      </group>
    </Stage>
  )
}
