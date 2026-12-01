import { forwardRef, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { Text, RoundedBox, Billboard } from '@react-three/drei'
import displayFont from '@fontsource/shrikhand/files/shrikhand-latin-400-normal.woff?url'
import textFont from '@fontsource/instrument-sans/files/instrument-sans-latin-600-normal.woff?url'
import { at } from '../content.js'
import { tl, presence, lerp } from '../timeline.js'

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

export function Stage({ from, to = from, ranges = [[from, to]], position = [0, 0, 0], onFrame, children }) {
  const ref = useRef()
  useFrame(() => {
    const { s, t } = tl
    const range = ranges.find(([a, b = a]) => s > at(a) - 1 && s < at(b) + 1)
    const w = range ? presence(s, ...range) : 0
    const g = ref.current
    g.visible = w > 0.001
    if (!g.visible) return
    // Use the same pivot for pieces that share a stop, so their layout survives the hand-off.
    const exiting = s > at(range[1] ?? range[0])
    g.position.set(lerp(1.6, position[0], w) + (exiting ? 1.12 : 0.12) * (1 - w),
      position[1] * w + (exiting ? 2.05 : -1) * (1 - w),
      lerp(-0.5, position[2], w) - (exiting ? 1.2 : 0.2) * (1 - w))
    g.scale.setScalar(w)
    onFrame?.(w, s, t)
  })
  return <group ref={ref}>{children}</group>
}

// A rounded slab with a heading and body text: SWOT, options, growth matrix, timeline gates.
function TileFace({ w, h, ink = '#33200f', accent, title, body, titleSize, bodySize, ...props }) {
  const bodyRef = useRef()
  const titleY = h / 2 - 0.14
  return (
    <group {...props}>
      {accent && (
        <mesh position={[0, h / 2 - 0.035, 0]}>
          <planeGeometry args={[w - 0.08, 0.05]} />
          <meshBasicMaterial color={accent} toneMapped={false} />
        </mesh>
      )}
      <Label position={[-w / 2 + 0.1, titleY, 0]} anchorX="left" anchorY="top" size={titleSize} color={ink} maxWidth={w - 0.2}
        onSync={(text) => {
          if (bodyRef.current) bodyRef.current.position.y = titleY + text.textRenderInfo.blockBounds[1] - 0.07
        }}>
        {title}
      </Label>
      {body && (
        <Label ref={bodyRef} position={[-w / 2 + 0.1, titleY - titleSize - 0.07, 0]} anchorX="left" anchorY="top" size={bodySize} color={ink} maxWidth={w - 0.2} lineHeight={1.2} fillOpacity={0.85} plain>
          {body}
        </Label>
      )}
    </group>
  )
}

export function Tile({ w, h, color = '#fffaf2', back, titleSize, bodySize, ...face }) {
  return (
    <group>
      <RoundedBox args={[w, h, 0.08]} radius={0.04} smoothness={4}>
        <meshStandardMaterial color={color} roughness={0.55} />
      </RoundedBox>
      <TileFace w={w} h={h} titleSize={titleSize} bodySize={bodySize} position={[0, 0, 0.045]} {...face} />
      {back && <TileFace w={w} h={h} titleSize={titleSize} bodySize={bodySize} position={[0, 0, -0.045]} rotation-y={Math.PI} {...back} />}
    </group>
  )
}

// Text that always faces the camera, for labels placed on curved or turning objects.
export const Tag = ({ position, labelOffset, ...props }) => (
  <Billboard position={position}><Label position={labelOffset} {...props} /></Billboard>
)
