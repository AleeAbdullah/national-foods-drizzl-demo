import { useMemo, useRef } from 'react'
import { Clone } from '@react-three/drei'
import * as THREE from 'three'
import { at } from '../content.js'
import { seg, useModel } from '../timeline.js'
import { Stage, Label } from './kit.jsx'

// Notice, try, repeat, believe: four objects joined by a glowing path with a pulse running along it.
const K = 8
export const TRY_POSITION = [1.26, -1.0, 0.1]
export const BELIEVE_POSITION = [2.78, -1.0, -0.9]
const STATIONS = [
  ['Notice', [0.56, -0.98, 0.25], 0.25],
  ['Try', TRY_POSITION],
  ['Repeat', [1.98, -1.0, -0.4], -0.35],
  ['Believe', BELIEVE_POSITION],
]

export default function Journey() {
  const models = [useModel('phone'), null, useModel('voucher-card'), null]
  const items = useRef([])
  const pulse = useRef()
  const path = useMemo(() => new THREE.CatmullRomCurve3(STATIONS.map(([, p]) => new THREE.Vector3(p[0], p[1] - 0.05, p[2]))), [])
  const tube = useMemo(() => new THREE.TubeGeometry(path, 120, 0.02, 8), [path])
  const line = useRef()

  const onFrame = (w, s, t) => {
    const j = at('journey')
    items.current.forEach((g, i) => {
      const q = seg(s, j - 0.7 + i * 0.12, j - 0.3 + i * 0.12)
      g.scale.setScalar(Math.max(0.001, q))
      g.rotation.y = STATIONS[i][2] + Math.sin(t * 0.6 + i) * 0.12
    })
    line.current.geometry.setDrawRange(0, Math.floor((tube.index.count * seg(s, j - 0.5, j)) / 3) * 3)
    pulse.current.position.copy(path.getPointAt((t * 0.25) % 1))
    pulse.current.visible = s > j - 0.1
  }

  return (
    <Stage from="journey" onFrame={onFrame}>
      <mesh ref={line} geometry={tube}>
        <meshStandardMaterial color="#0f6b52" emissive="#2fd6a0" emissiveIntensity={0.8} toneMapped={false} />
      </mesh>
      <mesh ref={pulse}>
        <sphereGeometry args={[0.07, 24, 12]} />
        <meshBasicMaterial color="#e9fff7" toneMapped={false} />
      </mesh>
      {STATIONS.map(([label, p], i) => (
        <group key={label} position={p}>
          {models[i] && (
            <group ref={(g) => (items.current[i] = g)}>
              <Clone object={models[i]} scale={K} />
            </group>
          )}
          <Label position={[0, -0.22, 0.3]} size={0.17} color="#0f2f28">{label}</Label>
        </group>
      ))}
    </Stage>
  )
}
