import { useMemo, useRef } from 'react'
import * as THREE from 'three'
import { at } from '../content.js'
import { seg, useModel, localPos } from '../timeline.js'
import { Stage, Tag } from './kit.jsx'

// The globe turns Pakistan to face the room; export arcs fly out, then revenue bars rise.
const G = 2.6 // globe is 1 m across
const BAR_HEIGHT = 0.42
const MARKETS = [
  ['MiddleEast', 'Middle East and KSA', 23.1],
  ['UK', 'Europe and UK', 20.3],
  ['Canada', 'Canada', 16.5],
  ['Bangladesh', 'New: Bangladesh', 0],
]
const TAG_STYLE = { renderOrder: 2, 'material-depthTest': false, outlineColor: '#172235', outlineWidth: '9%' }

export default function Globe() {
  const globe = useModel('globe')
  const spin = useRef()
  const arcs = useRef([])
  const bars = useRef([])
  const home = useRef()

  const geo = useMemo(() => {
    const v = (name) => localPos(globe, name, new THREE.Vector3(0, 0, 0.5))
    const pakMesh = globe.getObjectByName('PakistanSurface')
    let mesh
    pakMesh?.traverse((o) => { if (!mesh && o.isMesh) mesh = o })
    if (mesh && !mesh.geometry.boundingBox) mesh.geometry.computeBoundingBox()
    const pak = mesh ? globe.worldToLocal(mesh.localToWorld(mesh.geometry.boundingBox.getCenter(new THREE.Vector3()))) : v('Pakistan')
    if (mesh) {
      mesh.material = mesh.material.clone()
      mesh.material.emissive = new THREE.Color('#e3261b')
    }
    // Rotate so Pakistan faces the camera, tipped slightly up.
    const face = new THREE.Quaternion().setFromUnitVectors(pak.clone().normalize(), new THREE.Vector3(-0.35, 0.3, 0.88).normalize())
    const marketsFace = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(-0.12, 0.88, 0.44).normalize(), new THREE.Vector3(0, 0, 1))
    const arcsGeo = MARKETS.map(([node]) => {
      const end = v(node)
      const mid = pak.clone().add(end).multiplyScalar(0.5).normalize().multiplyScalar(0.5 + pak.distanceTo(end) * 0.45)
      return new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(pak, mid, end), 64, 0.004, 6)
    })
    return { face, marketsFace, arcsGeo, pakMat: mesh?.material, pak, ends: MARKETS.map(([node]) => v(node)) }
  }, [globe])

  const onFrame = (w, s, t) => {
    const r1 = at('reach-1')
    const r2 = at('reach-2')
    const grow = seg(s, r2 - 0.6, r2) * (1 - seg(s, r2 + 0.2, r2 + 0.6))
    // Tip toward the north on the revenue stop so Canada and Pakistan both face the room.
    spin.current.quaternion.copy(geo.face).slerp(geo.marketsFace, grow)
    spin.current.rotateOnWorldAxis(new THREE.Vector3(0, 1, 0), Math.sin(t * 0.2) * (0.18 - 0.12 * grow) + (1 - w) * 1.5)
    if (geo.pakMat) geo.pakMat.emissiveIntensity = 0.4 + seg(s, r1 - 0.5, r1) * 1.6
    arcs.current.forEach((m, i) => m.geometry.setDrawRange(0, Math.floor((m.geometry.index.count * seg(s, r1 - 0.4 + i * 0.12, r1 + i * 0.12)) / 3) * 3))
    bars.current.forEach((g) => g && ((g.scale.y = Math.max(0.001, grow)), (g.visible = grow > 0.01)))
    home.current.scale.y = Math.max(0.001, grow)
    home.current.visible = grow > 0.01
  }

  const up = (p) => new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), p.clone().normalize())

  return (
    <Stage from="reach-1" to="reach-2" position={[1.5, -0.05, -0.6]} onFrame={onFrame}>
      <group ref={spin} scale={G}>
        <primitive object={globe} />
        {geo.arcsGeo.map((g, i) => (
          <mesh key={i} geometry={g} ref={(m) => (arcs.current[i] = m)}>
            <meshBasicMaterial color="#ffd27a" toneMapped={false} />
          </mesh>
        ))}
        {/* Pakistan's share of revenue towers over the export markets. */}
        <group position={geo.pak} quaternion={up(geo.pak)}>
          <group ref={home}>
            <mesh position={[0, BAR_HEIGHT / 2, 0]}>
              <cylinderGeometry args={[0.025, 0.025, BAR_HEIGHT, 24]} />
              <meshStandardMaterial color="#e3261b" emissive="#e3261b" emissiveIntensity={1.5} toneMapped={false} />
            </mesh>
            <Tag position={[0, BAR_HEIGHT, 0]} labelOffset={[0.02, -0.047, 0]} size={0.061} {...TAG_STYLE}>94.4%</Tag>
          </group>
        </group>
        {MARKETS.map(([node, , v], i) => v > 0 && (
          <group key={node} position={geo.ends[i]} quaternion={up(geo.ends[i])}>
            <group ref={(g) => (bars.current[i] = g)}>
              <mesh position={[0, (v / 94.4) * BAR_HEIGHT / 2, 0]}>
                <cylinderGeometry args={[0.018, 0.018, (v / 94.4) * BAR_HEIGHT, 16]} />
                <meshStandardMaterial color="#ffd27a" emissive="#ffb347" emissiveIntensity={1.2} toneMapped={false} />
              </mesh>
              <Tag position={[0, (v / 94.4) * BAR_HEIGHT, 0]} labelOffset={[0, 0.048, 0]} size={0.05} {...TAG_STYLE}>{`${v}%`}</Tag>
            </group>
          </group>
        ))}
      </group>
    </Stage>
  )
}
