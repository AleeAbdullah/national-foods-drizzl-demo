import { useRef } from 'react'
import { at } from '../content.js'
import { seg } from '../timeline.js'
import { Stage, Label } from './kit.jsx'

// A perceptual map (our interpretation, as in the report): trust grows to the right, boldness to the back.
export const MAP_POSITION = [1.35, -0.75, -1.4]
export const MAP_ROTATION = [0.5, -0.4, 0]
export const MAP_SCALE = 0.85
export const NATIONAL_PILLAR = [0.9, 0.25, 0.9]
export const DRIZZL_PILLAR = [0.9, 0.45, -1.2]
export default function Positioning() {
  const pillars = useRef([])

  const onFrame = (_, s) => {
    const p = at('pos-1')
    pillars.current.forEach((g, i) => g && (g.scale.y = Math.max(0.001, seg(s, p - 0.6 + i * 0.1, p - 0.25 + i * 0.1))))
  }

  const Pillar = ({ i, h, colour, label, children }) => (
    <group>
      <group ref={(g) => (pillars.current[i] = g)}>
        <mesh position={[0, h / 2, 0]}>
          <cylinderGeometry args={[0.16, 0.16, h, 32]} />
          <meshStandardMaterial color={colour} emissive={colour} emissiveIntensity={0.6} roughness={0.3} />
        </mesh>
      </group>
      <group position={[0, h, 0]}>{children}</group>
      <Label position={[0, 0.02, 0.42]} size={0.17} color="#33200f" rotation={[-Math.PI / 2, 0, 0]}>{label}</Label>
    </group>
  )

  return (
    <Stage from="pos-1" position={MAP_POSITION} onFrame={onFrame}>
      <group rotation={MAP_ROTATION} scale={MAP_SCALE}>
        <mesh rotation={[-Math.PI / 2, 0, 0]}>
          <planeGeometry args={[3.4, 3.4]} />
          <meshStandardMaterial color="#f7eedd" roughness={0.8} />
        </mesh>
        <gridHelper args={[3.4, 8, '#c9b48f', '#e2d3b6']} position={[0, 0.005, 0]} />
        <Label position={[0, 0.02, 1.85]} rotation={[-Math.PI / 2, 0, 0]} size={0.13} plain color="#33200f">Traditional</Label>
        <Label position={[0, 0.02, -1.85]} rotation={[-Math.PI / 2, 0, 0]} size={0.13} plain color="#33200f">Bold and new</Label>
        <Label position={[1.9, 0.02, 0]} rotation={[-Math.PI / 2, 0, Math.PI / 2]} size={0.13} plain color="#33200f">Trusted</Label>
        <Label position={[-1.9, 0.02, 0]} rotation={[-Math.PI / 2, 0, Math.PI / 2]} size={0.13} plain color="#33200f">Unfamiliar</Label>

        <group position={[NATIONAL_PILLAR[0], 0, NATIONAL_PILLAR[2]]}>
          <Pillar i={0} h={NATIONAL_PILLAR[1]} colour="#e3261b" label="National" />
        </group>
        <group position={[0.15, 0, 1.0]}>
          <Pillar i={1} h={0.25} colour="#8a8278" label="Shan">
            <mesh position={[0, 0.24, 0]}>
              <boxGeometry args={[0.32, 0.48, 0.1]} />
              <meshStandardMaterial color="#b9b0a4" roughness={0.6} />
            </mesh>
          </Pillar>
        </group>
        <group position={[DRIZZL_PILLAR[0], 0, DRIZZL_PILLAR[2]]}>
          <Pillar i={2} h={DRIZZL_PILLAR[1]} colour="#3fd0a0" label="Drizz'l" />
        </group>
      </group>
    </Stage>
  )
}
