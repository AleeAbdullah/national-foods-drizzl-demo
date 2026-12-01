import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { useGLTF, useTexture } from '@react-three/drei'
import * as THREE from 'three'
import { CHAPTERS, FLAVOURS, STOPS } from './content.js'
import { tl } from './timeline.js'

const themes = {
  heritage: ['rosette', 'rosette'],
  reach: ['star', 'star'],
  faded: ['rosette', 'rosette'],
  research: ['qr', 'qr'],
  drizzl: ['chilli', 'lime'],
  strategy: ['rosette', 'rosette'],
  sevenps: ['heptagram', 'heptagram'],
  lahore: ['jaali', 'jaali'],
}
const patterns = [
  ...Object.keys(themes).map((theme) => ({ key: theme, theme, url: `/textures/backdrops/${theme}.webp` })),
  ...FLAVOURS.map(({ key }) => ({ key, theme: 'drizzl', url: `/textures/drizzl/${key}-sleeve.webp`, sleeve: true })),
]
const patternUrls = patterns.map(({ url }) => url)
const patternIndex = Object.fromEntries(patterns.map(({ key }, i) => [key, i]))
const motifs = [...new Set(Object.values(themes).flat())]
const tileUrls = motifs.map((motif) => `/models/tile-${motif}.glb`)

// Corner tiles stay at the edge of the product side even as the camera and aspect ratio shift.
const slots = [
  { x: .76, y: .56, z: -5.3, size: .2, alpha: .8, tilt: -.28 }, // below the Chapters button
  { x: .8, y: -.6, z: -2.9, size: .24, alpha: .55, tilt: .34 },
]
const vertexShader = /* glsl */ `
  varying vec2 screenUv;
  void main() {
    screenUv = uv;
    gl_Position = vec4(position.xy, 1.0, 1.0);
  }
`
const fragmentShader = /* glsl */ `
  varying vec2 screenUv;
  uniform sampler2D patternA, patternB;
  uniform vec2 scaleA, scaleB, parallax;
  uniform vec3 themeColor;
  uniform float blend, aspect;

  void main() {
    vec2 uv = (screenUv - .5) * vec2(aspect, 1.) + parallax;
    float a = texture2D(patternA, uv * scaleA.x + .5).r;
    float b = texture2D(patternB, uv * scaleB.x + .5).r;
    float motif = mix(a * scaleA.y, b * scaleB.y, blend);
    float productSide = smoothstep(.43, .72, screenUv.x);
    vec2 lightPos = (screenUv - vec2(.73, .54)) * vec2(1.45, 1.);
    float light = exp(-6. * dot(lightPos, lightPos));
    float edge = smoothstep(.27, .70, length(screenUv - .5));
    float shade = .94 + .15 * light * productSide - .13 * edge;
    shade += motif * mix(.04, .15, productSide); // strong enough to survive a washed-out projector
    gl_FragColor = vec4(themeColor * shade, 1.);
    #include <colorspace_fragment>
  }
`

function setPattern(map, scale, texture, index) {
  const { sleeve, theme } = patterns[index]
  map.value = texture[index]
  scale.value.set(sleeve ? .46 : theme === 'drizzl' ? 1.75 : 2.45, sleeve ? .78 : 1)
}

function themeWeight(theme, from, to, blend) {
  const a = patterns[from].theme === theme
  const b = patterns[to].theme === theme
  return (a ? 1 - blend : 0) + (b ? blend : 0)
}

export default function Backdrop({ themeColor }) {
  const texture = useTexture(patternUrls)
  const models = useGLTF(tileUrls, '/draco/')
  const transition = useRef({ from: 0, to: 0, blend: 1 })
  const surface = useRef()
  const groups = useRef([])
  const { uniforms, tiles } = useMemo(() => {
    texture.forEach((map, i) => {
      map.colorSpace = THREE.NoColorSpace
      map.wrapS = map.wrapT = patterns[i].sleeve ? THREE.MirroredRepeatWrapping : THREE.RepeatWrapping
      map.needsUpdate = true
    })
    const uniforms = {
      themeColor: { value: themeColor },
      patternA: { value: texture[0] }, patternB: { value: texture[0] },
      scaleA: { value: new THREE.Vector2() }, scaleB: { value: new THREE.Vector2() },
      parallax: { value: new THREE.Vector2() }, blend: { value: 1 }, aspect: { value: 1 },
    }
    const tiles = Object.entries(themes).flatMap(([theme, names]) => names.map((motif, i) => {
      const model = models[motifs.indexOf(motif)].scene
      const meshes = model.children.map((mesh) => ({
        mesh, relief: mesh.name.endsWith('relief'),
      }))
      return { theme, slot: slots[i], index: i, meshes }
    }))
    return { uniforms, tiles }
  }, [themeColor, texture, models])

  useFrame(({ camera, size }, dt) => {
    const stop = STOPS[Math.min(STOPS.length - 1, Math.round(tl.s))]
    const chapter = CHAPTERS[stop.chapter]
    const wanted = patternIndex[stop.layout === 'flavours' ? FLAVOURS[tl.flavour].key : chapter.backdrop]
    const fade = transition.current
    const uniforms = surface.current.uniforms

    if (wanted === fade.from && wanted !== fade.to) {
      fade.from = fade.to
      fade.to = wanted
      fade.blend = 1 - fade.blend
    } else if (wanted !== fade.to && fade.blend >= .99) {
      fade.from = fade.to
      fade.to = wanted
      fade.blend = 0
    }
    // Finish a fade quickly if the clicker moves past its destination.
    fade.blend = THREE.MathUtils.damp(fade.blend, 1, wanted === fade.to ? 3 : 14, dt)
    setPattern(uniforms.patternA, uniforms.scaleA, texture, fade.from)
    setPattern(uniforms.patternB, uniforms.scaleB, texture, fade.to)
    const aspect = size.width / size.height
    uniforms.blend.value = fade.blend
    uniforms.aspect.value = aspect
    uniforms.parallax.value.set(camera.position.x * .08, camera.position.y * .08)

    const halfFov = THREE.MathUtils.degToRad(camera.fov / 2)
    tiles.forEach(({ theme, slot, index }, i) => {
      const group = groups.current[i]
      const weight = themeWeight(theme, fade.from, fade.to, fade.blend)
      group.visible = weight > .01
      if (!group.visible) return

      const { x, y, z, size, alpha, tilt } = slot
      const h = Math.tan(halfFov) * (camera.position.z - z)
      const time = tl.t * .33 + index * 2.3
      const driftX = tl.still ? 0 : .028 * Math.sin(time)
      const driftY = tl.still ? 0 : .034 * Math.cos(time * .8)
      const smallScreen = aspect < 1.12
      group.position.set((x + driftX + (1 - weight) * .13) * h * aspect, (smallScreen ? .68 + index * .27 : y + driftY) * h, z)
      group.rotation.set(tilt, -.31 + driftX * 2, tilt + driftY * 2)
      group.scale.setScalar(h * size * Math.min(1, aspect))
      const opacity = weight * alpha * (theme === 'faded' ? .68 : 1)
      for (const mesh of group.children) {
        const material = mesh.material
        const relief = material.userData.relief
        material.color.copy(themeColor).multiplyScalar(relief ? .99 : .62)
        material.opacity = opacity * (relief ? .88 : .57)
      }
    })
  })

  return (
    <>
      <mesh renderOrder={-10} frustumCulled={false}>
        <planeGeometry args={[2, 2]} />
        <shaderMaterial ref={surface} {...{ uniforms, vertexShader, fragmentShader }} depthTest={false} depthWrite={false} toneMapped={false} />
      </mesh>
      {tiles.map(({ theme, index, meshes }, i) => (
        <group key={`${theme}-${index}`} ref={(group) => { groups.current[i] = group }} visible={false}>
          {meshes.map(({ mesh, relief }) => (
            <mesh key={mesh.name} geometry={mesh.geometry} position={mesh.position} quaternion={mesh.quaternion}>
              <meshStandardMaterial
                roughness={relief ? .53 : .66}
                metalness={mesh.material.metalness}
                envMapIntensity={.35}
                transparent
                depthWrite={false}
                toneMapped={false}
                userData={{ relief }}
              />
            </mesh>
          ))}
        </group>
      ))}
    </>
  )
}
