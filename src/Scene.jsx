import { Component, Suspense, useMemo, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { Environment, Lightformer } from '@react-three/drei'
import { EffectComposer, Bloom, Vignette } from '@react-three/postprocessing'
import * as THREE from 'three'
import { N, STOPS, FLAVOURS } from './content.js'
import { tl } from './timeline.js'
import { nav } from './nav.js'
import Backdrop from './Backdrop.jsx'
import Actors from './pieces/Actors.jsx'
import History from './pieces/History.jsx'
import Family from './pieces/Family.jsx'
import Globe from './pieces/Globe.jsx'
import Crowd from './pieces/Crowd.jsx'
import Research from './pieces/Research.jsx'
import Shelf from './pieces/Shelf.jsx'
import Positioning from './pieces/Positioning.jsx'
import Charts from './pieces/Charts.jsx'
import Journey from './pieces/Journey.jsx'
import Lahore from './pieces/Lahore.jsx'
import SevenPs from './pieces/SevenPs.jsx'

// One failed or missing model only hides its own set piece, never the whole canvas.
class Guard extends Component {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  componentDidCatch(error) { console.error(`[piece ${this.props.name}]`, error) }
  render() { return this.state.failed ? null : this.props.children }
}
const Piece = ({ name, children }) => (
  <Guard name={name}><Suspense fallback={null}>{children}</Suspense></Guard>
)

const luminance = ({ r, g, b }) => .2126 * r + .7152 * g + .0722 * b

export default function Scene({ onStop }) {
  const { camera, pointer } = useThree()
  const progress = useRef(0)
  const st = useRef({ stop: -1, bg: new THREE.Color('#8e1b14'), ink: new THREE.Color('#fff3e4'), tmp: new THREE.Color() })
  tl.still = useMemo(() => window.matchMedia('(prefers-reduced-motion: reduce)').matches, [])

  useFrame(({ clock }, dt) => {
    const el = document.scrollingElement
    const max = el.scrollHeight - el.clientHeight
    const target = max > 0 ? el.scrollTop / max : 0
    progress.current = nav.snap ? target : THREE.MathUtils.damp(progress.current, target, 4.5, dt)
    nav.snap = false
    tl.s = progress.current * (N - 1)
    tl.t = tl.still ? 0 : clock.elapsedTime

    const o = st.current
    const stop = Math.min(N - 1, Math.round(tl.s))
    if (stop !== o.stop) onStop((o.stop = stop))

    // Background and text colour glide toward the stop's theme (the flavour stop uses the flavour's).
    const here = STOPS[stop]
    const [bg, ink] = here.layout === 'flavours' ? [FLAVOURS[tl.flavour].bg, FLAVOURS[tl.flavour].ink] : here.theme
    const k = 1 - Math.exp(-dt * 3)
    o.bg.lerp(o.tmp.set(bg), k)
    o.ink.lerp(o.tmp.set(ink), k)
    document.documentElement.style.setProperty('--bg', `#${o.bg.getHexString()}`)
    // Light and dark inks can pass through an unreadable midpoint on a palette change.
    const ground = luminance(o.bg) * .86 + .05
    const text = luminance(o.ink) + .05
    const contrast = Math.max(ground, text) / Math.min(ground, text)
    const readableInk = contrast >= 4.5 ? `#${o.ink.getHexString()}` : ground > Math.sqrt(.05 * 1.05) ? '#000' : '#fff'
    document.documentElement.style.setProperty('--ink', readableInk)

    // Gentle parallax so the scene breathes while the presenter talks.
    camera.position.x = THREE.MathUtils.lerp(camera.position.x, tl.still ? 0 : pointer.x * 0.25, 0.04)
    camera.position.y = THREE.MathUtils.lerp(camera.position.y, tl.still ? 0 : pointer.y * 0.15, 0.04)
    camera.lookAt(0, 0, 0)
  }, -1)

  return (
    <>
      <Piece name="backdrop"><Backdrop themeColor={st.current.bg} /></Piece>
      <Environment resolution={256}>
        <Lightformer intensity={3} position={[0, 4, 4]} scale={[8, 3, 1]} />
        <Lightformer intensity={2} position={[-5, 1, 2]} rotation-y={Math.PI / 2} scale={[6, 4, 1]} />
        <Lightformer intensity={1.5} position={[5, 0, -2]} rotation-y={-Math.PI / 2} scale={[4, 6, 1]} color="#ffd9b0" />
        <Lightformer form="ring" intensity={4} position={[2, 2, 6]} scale={2} />
      </Environment>
      <ambientLight intensity={0.25} />
      <directionalLight position={[3, 5, 4]} intensity={1.2} />

      <Piece name="actors"><Actors /></Piece>
      <Piece name="history"><History /></Piece>
      <Piece name="family"><Family /></Piece>
      <Piece name="globe"><Globe /></Piece>
      <Piece name="crowd"><Crowd /></Piece>
      <Piece name="research"><Research /></Piece>
      <Piece name="shelf"><Shelf /></Piece>
      <Piece name="positioning"><Positioning /></Piece>
      <Piece name="charts"><Charts /></Piece>
      <Piece name="journey"><Journey /></Piece>
      <Piece name="lahore"><Lahore /></Piece>
      <Piece name="sevenps"><SevenPs /></Piece>

      <EffectComposer multisampling={4}>
        <Bloom mipmapBlur intensity={0.7} luminanceThreshold={0.85} luminanceSmoothing={0.2} />
        <Vignette offset={0.3} darkness={0.45} />
      </EffectComposer>
    </>
  )
}
