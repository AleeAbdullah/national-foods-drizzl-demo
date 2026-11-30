import { useMemo, useRef } from 'react'
import { Clone } from '@react-three/drei'
import * as THREE from 'three'
import { at } from '../content.js'
import { seg, lerp, useModel, mulberry32, localPos } from '../timeline.js'
import { Stage } from './kit.jsx'

// The Lahore pilot: the diorama with 50 outlets lighting up, then a partner roll cart stocking Drizz'l.
const D = 4.6 // diorama tile is ~1 m across
const CART = 1.6 // cart is 1.6 m wide

export default function Lahore() {
  const lahore = useModel('lahore-diorama')
  const pin = useModel('outlet-pin')
  const cart = useModel('roll-cart')
  const bottle = useModel('drizzl-bottle')
  const pinsRef = useRef()
  const tile = useRef()

  const pins = useMemo(() => ['#e3261b', '#3fd0a0'].map((c) => {
    const m = new THREE.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: 1.6, toneMapped: false })
    const o = pin.clone()
    o.traverse((x) => x.isMesh && (x.material = m))
    return o
  }), [pin])
  const spots = useMemo(() => {
    const rnd = mulberry32(50)
    return Array.from({ length: 50 }, () => {
      const a = rnd() * Math.PI * 2
      const r = 0.12 + Math.sqrt(rnd()) * 0.32
      return [Math.cos(a) * r, Math.sin(a) * r, rnd()]
    })
  }, [])
  const slots = useMemo(() => ['BottleSlotA', 'BottleSlotB'].map((n) => localPos(cart, n)), [cart])

  const onDiorama = (w, s, t) => {
    const p = at('pilot-1')
    tile.current.rotation.set(0.55, lerp(-0.8, -0.45, w) + Math.sin(t * 0.25) * 0.12, 0)
    pinsRef.current.children.forEach((o, i) => {
      const d = seg(s, p - 0.45 + spots[i][2] * 0.3, p - 0.3 + spots[i][2] * 0.3)
      o.visible = d > 0.001
      o.position.y = lerp(0.35, 0, d)
      o.scale.setScalar(d * 1.6)
    })
  }

  return (
    <>
      <Stage from="pilot-1" position={[1.55, -1.3, -0.6]} drop={8} onFrame={onDiorama}>
        <group ref={tile} scale={D}>
          <primitive object={lahore} />
          <group ref={pinsRef}>
            {spots.map(([x, z], i) => (
              <group key={i} position={[x, 0, z]}><Clone object={pins[i % 3 ? 0 : 1]} /></group>
            ))}
          </group>
        </group>
      </Stage>

      <Stage from="pilot-2" position={[1.5, -2.1, -0.8]}>
        <pointLight position={[0.6, 3.2, 2.4]} intensity={14} distance={9} color="#fff2dd" />
        <group scale={CART} rotation={[0.05, -0.35, 0]}>
          <primitive object={cart} />
          {slots.map((p, i) => (
            <group key={i} position={p}><Clone object={bottle} /></group>
          ))}
        </group>
      </Stage>
    </>
  )
}
