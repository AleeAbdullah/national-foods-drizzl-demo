import { useRef } from 'react'
import { at } from '../content.js'
import { seg } from '../timeline.js'
import { Stage, Label } from './kit.jsx'

// Research chapters: data sources and the awareness funnel.
const SOURCES = ['Household panel', 'Retail audits', 'Foresight research', 'WhatsApp insights', 'Market intelligence']
const FUNNEL = [
  ['Aided awareness', 'knows the brand when named', '#f3d3cf', 1.0],
  ['Spontaneous recall', 'names it without a prompt', '#c9817a', 0.74],
  ['Top of mind', 'names it first', '#8e1b14', 0.5],
]

export default function Research() {
  const rings = useRef([])

  const onFunnel = (w, s) => {
    const r = at('res-2')
    rings.current.forEach((g, i) => g.scale.setScalar(Math.max(0.001, seg(s, r - 0.6 + i * 0.12, r - 0.2 + i * 0.12))))
  }
  return (
    <>
      <Stage from="res-1" position={[1.62, 0.33, 0.35]}>
        {SOURCES.map((name, i) => (
          <Label key={name} position={[(i % 2 ? 0.58 : -0.55), 0.88 - i * 0.31, 0]} size={0.14} plain color="#d9fff0">{name}</Label>
        ))}
      </Stage>

      <Stage from="res-2" position={[1.28, -1.03, 0]} onFrame={onFunnel}>
        <group rotation={[0.25, 0, 0]} scale={0.67}>
          {FUNNEL.map(([name, note, colour, r], i) => (
            <group key={name} position={[0, 2.2 - i * 0.85, 0]} ref={(g) => (rings.current[i] = g)}>
              <mesh>
                <cylinderGeometry args={[r * 1.4, r * 1.4 * 0.78, 0.7, 64, 1]} />
                <meshStandardMaterial color={colour} roughness={0.35} metalness={0.05} />
              </mesh>
              <Label position={[0, 0.06, r * 1.4 * 0.92 + 0.02]} size={0.15} color={i === 2 ? '#fff3e4' : '#33200f'}>{name}</Label>
              <Label position={[0, -0.16, r * 1.4 * 0.9 + 0.02]} size={0.08} plain color={i === 2 ? '#fff3e4' : '#33200f'}>{note}</Label>
            </group>
          ))}
        </group>
      </Stage>
    </>
  )
}
