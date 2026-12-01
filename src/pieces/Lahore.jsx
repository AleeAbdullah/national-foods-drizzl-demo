import { useMemo, useRef } from 'react'
import { Clone } from '@react-three/drei'
import * as THREE from 'three'
import { at } from '../content.js'
import { seg, lerp, useModel, mulberry32, localPos } from '../timeline.js'
import { Stage } from './kit.jsx'

// The Lahore pilot: the diorama with 50 outlets lighting up, then a partner roll cart stocking Drizz'l.
const D = 3.1 // diorama tile is ~1 m across
const CART = 1.14 // cart is 1.6 m wide

export default function Lahore() {
  const lahore = useModel('lahore-diorama')
  const pin = useModel('outlet-pin')
  const cart = useModel('roll-cart')
  const bottle = useModel('drizzl-bottle')
  const pinsRef = useRef()
  const tile = useRef()
  const kiosk = useRef()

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
    const rollIn = seg(s, p + 0.18, p + 0.9)
    kiosk.current.visible = rollIn > 0.001
    kiosk.current.scale.setScalar(CART * rollIn)
    kiosk.current.position.x = lerp(1.35, 0.35, rollIn)
    tile.current.position.y = -0.22 * rollIn
    tile.current.scale.setScalar(D - 0.5 * rollIn)
    tile.current.rotation.set(0.55, lerp(-0.8, -0.45, w) + Math.sin(t * 0.25) * 0.12, 0)
    pinsRef.current.children.forEach((o, i) => {
      const d = seg(s, p - 0.45 + spots[i][2] * 0.3, p - 0.3 + spots[i][2] * 0.3)
      o.visible = d > 0.001
      o.position.y = lerp(0.35, 0, d)
      o.scale.setScalar(d * 1.6)
    })
  }

  return (
    <Stage from="pilot-1" to="pilot-2" position={[1.55, -0.75, -0.85]} onFrame={onDiorama}>
      <group ref={tile} scale={D}>
        <primitive object={lahore} />
        <group ref={pinsRef}>
          {spots.map(([x, z], i) => (
            <group key={i} position={[x, 0, z]}><Clone object={pins[i % 3 ? 0 : 1]} /></group>
          ))}
        </group>
      </group>
      <group ref={kiosk} position={[0.35, -0.63, 0.45]} rotation={[0.05, -0.28, 0]}>
        <primitive object={cart} />
        {slots.map((p, i) => (
          <Clone key={i} position={[p.x - 0.4 + 0.14 * i, p.y, p.z + 0.07]} object={bottle} scale={2.5} />
        ))}
      </group>
    </Stage>
  )
}
