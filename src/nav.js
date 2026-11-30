import { N, STOPS } from './content.js'

// Page scroll is the single source of truth for where the presentation is.
export const nav = { snap: false }

const el = () => document.scrollingElement
const range = () => Math.max(1, el().scrollHeight - el().clientHeight)
export const currentStop = () => (el().scrollTop / range()) * (N - 1)

let raf
export function goTo(index) {
  const i = Math.max(0, Math.min(N - 1, Math.round(index)))
  cancelAnimationFrame(raf)
  const here = currentStop()
  const to = (i / (N - 1)) * range()

  // Far jumps cut behind a quick fade instead of sweeping every scene in between.
  if (Math.abs(i - here) > 2.2) {
    document.body.classList.add('cut')
    setTimeout(() => {
      el().scrollTop = to
      nav.snap = true
      setTimeout(() => document.body.classList.remove('cut'), 160)
    }, 280)
    return
  }

  const from = el().scrollTop
  const slow = STOPS[i].slow && i > here // the reveal plays slower going forward
  const dur = (slow ? 3600 : 1500) * Math.min(1.6, Math.max(0.7, Math.abs(i - here)))
  const t0 = performance.now()
  const tick = (now) => {
    const t = Math.min(1, (now - t0) / dur)
    el().scrollTop = from + (to - from) * (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2)
    if (t < 1) raf = requestAnimationFrame(tick)
  }
  raf = requestAnimationFrame(tick)
}

export const step = (dir) => {
  const here = currentStop()
  goTo(dir > 0 ? Math.floor(here + 0.02) + 1 : Math.ceil(here - 0.02) - 1)
}
