import { useRef } from 'react'
import { at } from '../content.js'
import { seg } from '../timeline.js'
import { Stage, Label } from './kit.jsx'

// Research chapters: data sources orbit inside the data cloud, the awareness funnel, blind tasting.
const SOURCES = ['Household panel', 'Retail audits', 'Foresight research', 'WhatsApp insights', 'Market intelligence']
const FUNNEL = [
  ['Aided awareness', 'knows the brand when named', '#f3d3cf', 1.0],
  ['Spontaneous recall', 'names it without a prompt', '#c9817a', 0.74],
  ['Top of mind', 'names it first', '#8e1b14', 0.5],
]
const CUPS = [['A', '#e86d16'], ['B', '#c9401c'], ['C', '#f2a33a']]

export default function Research() {
  const chips = useRef([])
  const rings = useRef([])
  const cups = useRef([])

  const onSources = (w, s, t) => {
    chips.current.forEach((c, i) => {
      const a = (i / SOURCES.length) * Math.PI * 2 + t * 0.15
      c.position.set(Math.cos(a) * 0.95, Math.sin(t * 0.6 + i) * 0.25 + (i - 2) * 0.35, Math.sin(a) * 0.9)
      c.fillOpacity = w
    })
  }
  const onFunnel = (w, s) => {
    const r = at('res-2')
    rings.current.forEach((g, i) => g.scale.setScalar(Math.max(0.001, seg(s, r - 0.6 + i * 0.12, r - 0.2 + i * 0.12))))
  }
  const onCups = (w, s, t) => {
    const r = at('test-1')
    cups.current.forEach((g, i) => {
      g.scale.setScalar(Math.max(0.001, seg(s, r - 0.6 + i * 0.1, r - 0.2 + i * 0.1)))
      g.position.y = Math.sin(t * 1.2 + i) * 0.04
    })
  }

  return (
    <>
      <Stage from="res-1" position={[1.4, 0, -0.6]} drop={0} onFrame={onSources}>
        {SOURCES.map((name, i) => (
          <Label key={name} ref={(l) => (chips.current[i] = l)} size={0.14} plain color="#d9fff0">{name}</Label>
        ))}
      </Stage>

      <Stage from="res-2" position={[1.5, -1.3, 0]} onFrame={onFunnel}>
        <group rotation={[0.25, 0, 0]} scale={0.75}>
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

      <Stage from="test-1" position={[1.5, -1.2, 0.2]} onFrame={onCups}>
        {CUPS.map(([letter, sauce], i) => (
          <group key={letter} position={[(i - 1) * 0.9, 0, 0]} ref={(g) => (cups.current[i] = g)}>
            <mesh position={[0, 0.3, 0]}>
              <cylinderGeometry args={[0.32, 0.24, 0.6, 48, 1, true]} />
              <meshPhysicalMaterial color="#ffffff" roughness={0.25} transmission={0.6} thickness={0.05} side={2} />
            </mesh>
            <mesh position={[0, 0.42, 0]} rotation={[-Math.PI / 2, 0, 0]}>
              <circleGeometry args={[0.29, 48]} />
              <meshStandardMaterial color={sauce} roughness={0.2} />
            </mesh>
            <Label position={[0, 0.95, 0]} size={0.32}>{letter}</Label>
          </group>
        ))}
        <Label position={[0, 1.6, 0]} size={0.12} plain>Blind tasting: which one would you buy?</Label>
      </Stage>
    </>
  )
}
