import * as THREE from 'three'
import { useGLTF } from '@react-three/drei'
import { at, N } from './content.js'

// Shared, mutable frame state: written once per frame by the Scene, read by every set piece.
// s is the damped position in stop units (0 = first stop, N-1 = last).
export const tl = { s: 0, t: 0, flavour: 0, still: false }

export const clamp01 = (x) => Math.min(1, Math.max(0, x))
export const ease = (x) => x * x * (3 - 2 * x)
export const seg = (s, a, b) => ease(clamp01((s - a) / (b - a)))
export const lerp = THREE.MathUtils.lerp
export const S = 15 // products are modelled in real metres; scale them up to scene units

// Presence of a set piece shown from stop `first` to stop `last`: eases in on the glide into
// `first` and out on the glide away from `last`, so it is fully settled on every stop it owns.
export function presence(s, first, last = first, pad = 0.7) {
  const a = at(first)
  const b = at(last)
  return seg(s, a - pad, a) * (1 - seg(s, b, b + pad))
}

// Keyframes: [stopId or index, offset, [x,y,z], [rx,ry,rz], scale]. Holds ends outside the range.
export function keys(list) {
  return list.map(([id, off, p, r, sc]) => [(typeof id === 'number' ? id : at(id)) + off, p, r, sc])
}
export function applyKeys(obj, ks, s) {
  let i = 0
  while (i < ks.length - 2 && s > ks[i + 1][0]) i++
  const [a, pa, ra, sa] = ks[i]
  const [b, pb, rb, sb] = ks[i + 1]
  const t = seg(s, a, b)
  obj.position.set(lerp(pa[0], pb[0], t), lerp(pa[1], pb[1], t), lerp(pa[2], pb[2], t))
  obj.rotation.set(lerp(ra[0], rb[0], t), lerp(ra[1], rb[1], t), lerp(ra[2], rb[2], t))
  obj.scale.setScalar(lerp(sa, sb, t))
}

export const useModel = (name) => useGLTF(`/models/${name}.glb`, '/draco/').scene

export function mulberry32(seed) {
  return () => {
    seed |= 0
    seed = (seed + 0x6d2b79f5) | 0
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

export const LAST = N - 1

// Position of a named node in its model's own space, whatever the model is currently parented to.
export function localPos(root, name, fallback = new THREE.Vector3()) {
  const node = root.getObjectByName(name)
  if (!node) return fallback.clone()
  root.updateMatrixWorld(true)
  return root.worldToLocal(node.getWorldPosition(new THREE.Vector3()))
}
