import { forwardRef, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { Text, RoundedBox, Billboard } from '@react-three/drei'
import displayFont from '@fontsource/shrikhand/files/shrikhand-latin-400-normal.woff?url'
import textFont from '@fontsource/instrument-sans/files/instrument-sans-latin-600-normal.woff?url'
import { tl, presence } from '../timeline.js'

// Shared building blocks for the code-built set pieces. Fonts are bundled so 3D text works offline.
export const FONT = displayFont
export const TEXT_FONT = textFont

export const Label = forwardRef(function Label({ children, size = 0.18, color = '#fff3e4', plain = false, ...props }, ref) {
  return (
    <Text ref={ref} font={plain ? TEXT_FONT : FONT} fontSize={size} color={color} anchorX="center" anchorY="middle" outlineWidth={0} {...props}>
      {children}
    </Text>
  )
})

// A set piece that rises in on the glide into its first stop and sinks away after its last.
// `ranges` lists separate [from, to] runs when a piece returns later; `onFrame(w, s, t)` lets
// children animate with the same presence weight.
export function Stage({ from, to = from, ranges = [[from, to]], position = [0, 0, 0], drop = 5, onFrame, children }) {
  const ref = useRef()
  useFrame(() => {
    const w = Math.max(...ranges.map(([a, b = a]) => presence(tl.s, a, b)))
    const g = ref.current
    g.visible = w > 0.001
    if (!g.visible) return
    g.position.set(position[0], position[1] - (1 - w) * drop, position[2])
    onFrame?.(w, tl.s, tl.t)
  })
  return <group ref={ref}>{children}</group>
}

// A rounded slab with a heading and body text: SWOT, options, growth matrix, timeline gates.
export function Tile({ w = 1.6, h = 1, color = '#fffaf2', ink = '#33200f', accent, title, body, titleSize = 0.13, bodySize = 0.075, ...props }) {
  return (
    <group {...props}>
      <RoundedBox args={[w, h, 0.08]} radius={0.04} smoothness={4}>
        <meshStandardMaterial color={color} roughness={0.55} />
      </RoundedBox>
      {accent && (
        <mesh position={[0, h / 2 - 0.035, 0.045]}>
          <planeGeometry args={[w - 0.08, 0.05]} />
          <meshBasicMaterial color={accent} toneMapped={false} />
        </mesh>
      )}
      <Label position={[-w / 2 + 0.1, h / 2 - 0.16, 0.05]} anchorX="left" anchorY="top" size={titleSize} color={ink} maxWidth={w - 0.2}>
        {title}
      </Label>
      {body && (
        <Label position={[-w / 2 + 0.1, h / 2 - 0.22 - titleSize * 2.6, 0.05]} anchorX="left" anchorY="top" size={bodySize} color={ink} maxWidth={w - 0.2} lineHeight={1.3} fillOpacity={0.85} plain>
          {body}
        </Label>
      )}
    </group>
  )
}

// Text that always faces the camera, for labels placed on curved or turning objects.
export const Tag = (props) => <Billboard><Label {...props} /></Billboard>
