import { useRef } from 'react'
import { Clone, RoundedBox } from '@react-three/drei'
import { at } from '../content.js'
import { seg, useModel, S } from '../timeline.js'
import { Stage, Label, Tile } from './kit.jsx'

// Report figures rebuilt as 3D objects. Each chart pops in on its own stop.

function Donut({ stop, parts, radius = 1.1, tube = 0.28, ink, centre, sub, position = [1.5, 0, -0.4] }) {
  const segs = useRef([])
  const onFrame = (w, s) => {
    const a = at(stop)
    segs.current.forEach((m, i) => m && m.scale.setScalar(Math.max(0.001, seg(s, a - 0.6 + i * 0.08, a - 0.25 + i * 0.08))))
  }
  const total = parts.reduce((n, p) => n + p[0], 0)
  let start = Math.PI / 2
  return (
    <Stage from={stop} position={position} onFrame={onFrame}>
      <group rotation={[-0.35, -0.3, 0]}>
        {parts.map(([v, colour, label], i) => {
          const arc = (v / total) * Math.PI * 2
          const mid = start - arc / 2
          const node = (
            <group key={i}>
              <group rotation={[0, 0, start - arc]} ref={(g) => (segs.current[i] = g)}>
                <mesh>
                  <torusGeometry args={[radius, tube, 32, 128, arc - 0.02]} />
                  <meshStandardMaterial color={colour} roughness={0.3} metalness={0.05} />
                </mesh>
              </group>
              {label && <Label position={[Math.cos(mid) * (radius + tube + 0.45), Math.sin(mid) * (radius + tube + 0.3), 0]} size={0.15} color={ink}>{label}</Label>}
            </group>
          )
          start -= arc
          return node
        })}
        {centre && <Label position={[0, 0.08, 0]} size={0.3} color={ink}>{centre}</Label>}
        {sub && <Label position={[0, -0.22, 0]} size={0.09} plain color={ink}>{sub}</Label>}
      </group>
    </Stage>
  )
}

function Bars({ stop, values, ink, colour = '#8e1b14', position }) {
  const bars = useRef([])
  const onFrame = (w, s) => {
    const a = at(stop)
    bars.current.forEach((g, i) => g && (g.scale.y = Math.max(0.001, seg(s, a - 0.6 + i * 0.07, a - 0.2 + i * 0.07))))
  }
  const max = Math.max(...values.map((v) => v[1]))
  return (
    <Stage from={stop} position={position} onFrame={onFrame}>
      <group rotation={[0.2, -0.35, 0]} scale={0.85}>
        {values.map(([label, v], i) => {
          const h = (v / max) * 1.6
          return (
            <group key={label} position={[(i - (values.length - 1) / 2) * 0.42, 0, 0]}>
              <group ref={(g) => (bars.current[i] = g)}>
                <RoundedBox args={[0.3, h, 0.3]} radius={0.04} position={[0, h / 2, 0]}>
                  <meshStandardMaterial color={colour} roughness={0.35} />
                </RoundedBox>
                <Label position={[0, h + 0.14, 0]} size={0.11} color={ink}>{String(v)}</Label>
              </group>
              <Label position={[0, -0.12, 0.16]} size={0.075} plain color={ink}>{label}</Label>
            </group>
          )
        })}
      </group>
    </Stage>
  )
}

function Tiles({ stop, cols = 2, w = 1.3, h = 1.0, gap = 0.1, items, position = [1.4, 0, -0.5], tilt = -0.22, titleSize = 0.095, bodySize = 0.068, ...rest }) {
  const tiles = useRef([])
  const onFrame = (_, s) => {
    const a = at(stop)
    tiles.current.forEach((g, i) => {
      const q = seg(s, a - 0.65 + i * 0.07, a - 0.25 + i * 0.07)
      g.rotation.x = (1 - q) * -Math.PI / 2
      g.scale.setScalar(Math.max(0.001, q))
    })
  }
  const rows = Math.ceil(items.length / cols)
  return (
    <Stage from={stop} position={position} onFrame={onFrame}>
      <group rotation={[0, tilt, 0]}>
        {items.map((it, i) => (
          <group key={it.title} position={[((i % cols) - (cols - 1) / 2) * (w + gap), ((rows - 1) / 2 - Math.floor(i / cols)) * (h + gap), 0]} ref={(g) => (tiles.current[i] = g)}>
            <Tile w={w} h={h} titleSize={titleSize} bodySize={bodySize} {...rest} {...it} />
          </group>
        ))}
      </group>
    </Stage>
  )
}

// The heritage box and the Drizz'l bottle side by side on two plinths.
function Duo({ stop, left = 'National core', right = "Drizz'l" }) {
  const box = useModel('national-biryani-box')
  const bottle = useModel('drizzl-bottle')
  const items = useRef([])
  const onFrame = (w, s, t) => items.current.forEach((g, i) => g && (g.rotation.y = Math.sin(t * 0.5 + i * 2) * 0.35))
  return (
    <Stage from={stop} position={[1.55, -1.6, -0.3]} onFrame={onFrame}>
      {[[-0.75, box, left, '#e3261b'], [0.75, bottle, right, '#3fd0a0']].map(([x, model, label, colour], i) => (
        <group key={label} position={[x, 0, 0]}>
          <mesh position={[0, 0.15, 0]}>
            <cylinderGeometry args={[0.5, 0.55, 0.3, 64]} />
            <meshStandardMaterial color={colour} roughness={0.35} />
          </mesh>
          <group position={[0, 0.3, 0]} ref={(g) => (items.current[i] = g)}>
            <Clone object={model} scale={S * 0.68} />
          </group>
          <Label position={[0, 0.15, 0.57]} size={0.11} color="#fff8ee">{label}</Label>
        </group>
      ))}
    </Stage>
  )
}

const DARK = '#33200f'
const LIGHT = '#fff3e4'

export default function Charts() {
  return (
    <>
      <Donut stop="brand-2" ink={LIGHT} parts={[[60, '#ffd27a', null], [40, '#5e1410', null]]} centre="~60%" sub="share in key categories" radius={0.55} tube={0.15} position={[1.9, 1.05, 0.4]} />
      <Duo stop="vis-2" />
      <Donut stop="grow-1" ink={DARK} parts={[[62, '#8e1b14', 'Volume'], [38, '#e8b4ad', 'Price']]} centre="62%" sub="from volume" radius={0.55} tube={0.16} position={[1.0, 0.95, -0.6]} />
      <Bars stop="grow-1" ink={DARK} position={[1.75, -1.75, -0.3]} values={[['FY22', 75], ['FY23', 83], ['FY24', 92], ['FY25', 94], ['FY26', 101]]} />
      <Tiles stop="grow-2" items={[
        { title: 'Market penetration', body: 'School ketchup activations and wider rural coverage', accent: '#8e1b14' },
        { title: 'Product development', body: "Drizz'l sauces, chicken powder and crunch oils", accent: '#3fd0a0', color: '#f3e0dc' },
        { title: 'Market development', body: 'Entering markets such as Bangladesh and Poland', accent: '#8e1b14' },
        { title: 'Diversification', body: "2017 investment in A-1's Canadian supply business, mostly sold in 2025", accent: '#8e1b14' },
      ]} />
      <Tiles stop="comp-1" items={[
        { title: 'Strengths', body: 'Shop coverage up 33%. Leading recipe mixes. Ketchup above PKR 12bn. Strong research and tracking.', accent: '#8e1b14' },
        { title: 'Weaknesses', body: 'Loved but not seen as innovative. Mass identity does not stretch to the niche. Inventory days up to 89.1.', accent: '#5f5a55' },
        { title: 'Opportunities', body: '60% born after 1996. E-commerce up 25%. Condiments growing 7.83% a year.', accent: '#3fd0a0' },
        { title: 'Threats', body: 'Gross margin down to 35%. Brands fighting for shelf space. Price-sensitive buyers.', accent: '#5f5a55' },
      ]} />
      <Duo stop="sol-1" left="Loved" right="Not yet bought again" />
      <Tiles stop="sol-2" cols={3} w={1.0} h={1.4} titleSize={0.085} items={[
        { title: 'A. Global flavours under National', body: 'Easy and consistent, but lacks youth appeal', accent: '#5f5a55' },
        { title: 'B. Cut price, widen access', body: 'Faster sales, but squeezes margins and stock', accent: '#5f5a55' },
        { title: 'C. Build re-purchase in one city', body: 'Slower, but proves it before expanding. Our choice.', accent: '#3fd0a0', color: '#e8fff6' },
      ]} />
      <Tiles stop="plan-1" cols={4} w={0.78} h={1.5} gap={0.08} items={[
        { title: 'Jan–Mar', body: 'Baseline survey, outlets, flavour and pack costing. Gate: viable packs only.', accent: '#ffd27a' },
        { title: 'Apr–Jun', body: 'Lahore pilot, recipe challenge, coupon tracking. Gate: beat the control area.', accent: '#ffd27a' },
        { title: 'Jul–Sep', body: 'Improve the offer, keep productive outlets. Gate: margin, stock, repeat.', accent: '#ffd27a' },
        { title: 'Oct–Dec', body: 'Repeat the image survey. Gate: expand, revise or stop.', accent: '#ffd27a' },
      ]} titleSize={0.1} bodySize={0.062} />
      <Donut stop="plan-2" ink={LIGHT} parts={[[30, '#ffd27a', 'Outlets 30%'], [25, '#3fd0a0', 'Digital 25%'], [20, '#e86d16', 'Trial packs 20%'], [15, '#f3d3cf', 'Shelf 15%'], [10, '#8a8278', 'Research 10%']]} centre="Pilot" sub="budget split" radius={0.7} tube={0.22} position={[1.45, -0.1, -0.6]} />
      <Duo stop="close-1" left="Loved" right="Innovative" />
    </>
  )
}
