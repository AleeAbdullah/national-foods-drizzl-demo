import { N, STOPS } from './content.js'

// Page scroll is the single source of truth for where the presentation is.
export const nav = { snap: false, target: null, finishedAt: -Infinity }

const el = () => document.scrollingElement
const range = () => Math.max(1, el().scrollHeight - el().clientHeight)
const currentStop = () => (el().scrollTop / range()) * (N - 1)

let raf, cut
function finish() {
  nav.target = null
  nav.finishedAt = performance.now()
}

export function goTo(index, stepping = false) {
  const i = Math.max(0, Math.min(N - 1, Math.round(index)))
  if (i === nav.target) return
  const interrupted = nav.target !== null
  cancelAnimationFrame(raf)
  clearTimeout(cut)
  const here = currentStop()
  const to = (i / (N - 1)) * range()
  nav.target = i

  // Far chapter jumps cut behind a quick fade instead of sweeping every scene in between.
  if (!stepping && Math.abs(i - here) > 2.2) {
    document.body.classList.add('cut')
    cut = setTimeout(() => {
      el().scrollTop = to
      nav.snap = true
      cut = setTimeout(() => {
        document.body.classList.remove('cut')
        finish()
      }, 160)
    }, 280)
    return
  }

  document.body.classList.remove('cut')
  const from = el().scrollTop
  if (Math.abs(to - from) < 1) return finish()
  const slow = STOPS[i].slow && i > here
  const dur = (slow ? 3600 : 1500) * Math.min(1.6, Math.max(0.7, Math.abs(i - here)))
  const t0 = performance.now()
  const tick = (now) => {
    const t = Math.min(1, (now - t0) / dur)
    const eased = slow || interrupted
      ? 1 - (1 - t) ** 2
      : t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2
    el().scrollTop = from + (to - from) * eased
    if (t < 1) raf = requestAnimationFrame(tick)
    else finish()
  }
  raf = requestAnimationFrame(tick)
}

export const step = (dir) => goTo((nav.target ?? Math.round(currentStop())) + dir, true)
