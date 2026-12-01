import { Suspense, useEffect, useState } from 'react'
import { Canvas } from '@react-three/fiber'
import { useProgress } from '@react-three/drei'
import Scene from './Scene.jsx'
import { CHAPTERS, STOPS, N, FLAVOURS, GROUP } from './content.js'
import { tl } from './timeline.js'
import { goTo, step, nav } from './nav.js'

const pad = (n) => String(n).padStart(2, '0')
const firstStop = (ci) => STOPS.findIndex((s) => s.chapter === ci)

export default function App() {
  const [stop, setStop] = useState(0)
  const [menu, setMenu] = useState(false)
  const [flavour, setFlavour] = useState(0)
  const here = STOPS[stop]
  const chapter = CHAPTERS[here.chapter]

  // Presenter controls: arrows, Page Up/Down and Space step; Home/End; M opens chapters; Esc closes.
  useEffect(() => {
    const onKey = (e) => {
      if (e.key === 'Escape') return setMenu(false)
      if (e.key === 'm' || e.key === 'M') return setMenu((m) => !m)
      if (menu) return
      if (e.target.closest?.('button') && (e.key === ' ' || e.key === 'Enter')) return
      const next = ['ArrowDown', 'ArrowRight', 'PageDown', ' '].includes(e.key)
      const prev = ['ArrowUp', 'ArrowLeft', 'PageUp'].includes(e.key)
      if (!next && !prev && e.key !== 'Home' && e.key !== 'End') return
      e.preventDefault()
      if (e.key === 'Home') return goTo(0)
      if (e.key === 'End') return goTo(N - 1)
      step(next ? 1 : -1)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [menu])

  useEffect(() => {
    let lastWheel = -Infinity
    const onWheel = (e) => {
      if (menu) return
      e.preventDefault()
      const now = performance.now()
      const quiet = now - lastWheel >= 200
      lastWheel = now
      if (e.deltaY && quiet && nav.target === null && now - nav.finishedAt >= 200) step(Math.sign(e.deltaY))
    }
    window.addEventListener('wheel', onWheel, { passive: false })
    return () => window.removeEventListener('wheel', onWheel)
  }, [menu])

  // Optional ?stop=N to open on a given stop (handy for rehearsing one section).
  useEffect(() => {
    const n = Number(new URLSearchParams(location.search).get('stop'))
    if (n > 0) requestAnimationFrame(() => {
      document.scrollingElement.scrollTop = (n / (N - 1)) * (document.scrollingElement.scrollHeight - innerHeight)
      nav.snap = true
    })
    if (import.meta.env.DEV) window.__goTo = goTo
  }, [])

  // Flavours cycle on their own while the flavour stop is showing; chips pick one directly.
  useEffect(() => {
    if (here.layout !== 'flavours') {
      tl.flavour = 0
      setFlavour(0)
      return
    }
    const id = setInterval(() => setFlavour((f) => (tl.flavour = (f + 1) % FLAVOURS.length)), 3200)
    return () => clearInterval(id)
  }, [here.layout])
  const pick = (i) => setFlavour((tl.flavour = i))

  const f = FLAVOURS[flavour]
  const { active, progress } = useProgress()
  return (
    <>
      <div className="stage">
        <Canvas camera={{ position: [0, 0, 7], fov: 35 }} dpr={[1, 2]}>
          <Suspense fallback={null}>
            <Scene onStop={setStop} />
          </Suspense>
        </Canvas>
      </div>
      <div style={{ height: `${N * 70}vh` }} />

      <header className="where" aria-live="polite">
        <span className="num">{pad(here.chapter + 1)}</span>
        <span>{chapter.group ? `${chapter.group}: ${chapter.title}` : chapter.title}</span>
      </header>

      <main className={`slide ${here.layout ?? ''}`} key={`stop-${stop}`}>
        {here.layout === 'flavours' ? (
          <>
            <h2 key={f.key} className="swap">{f.name}</h2>
            <p className="taste">{f.taste}</p>
            <div className="chips" role="group" aria-label="Flavours">
              {FLAVOURS.map((x, i) => (
                <button key={x.key} aria-pressed={i === flavour} onClick={() => pick(i)}>{x.name.replace('Portuguese ', '')}</button>
              ))}
            </div>
            <p className="lede">{here.p}</p>
          </>
        ) : (
          <>
            {here.layout === 'hero' ? <h1>{here.h}</h1> : <h2>{here.h}</h2>}
            {here.p && <p className="lede">{here.p}</p>}
            {here.list && <ul className="list">{here.list.map((x) => <li key={x}>{x}</li>)}</ul>}
            {here.facts && (
              <dl className="facts">
                {here.facts.map(([dt, dd]) => <div key={dt}><dt>{dt}</dt><dd>{dd}</dd></div>)}
              </dl>
            )}
            {here.rows && (
              <table className="rows">
                <thead><tr>{here.rows[0].map((c, i) => <th key={i}>{c}</th>)}</tr></thead>
                <tbody>{here.rows.slice(1).map((r) => <tr key={r[0]}>{r.map((c, i) => <td key={i}>{c}</td>)}</tr>)}</tbody>
              </table>
            )}
            {here.question && <p className="question">{here.question}</p>}
            {here.layout === 'hero' && <p className="hint">Use the arrow keys or a clicker. Press M for chapters.</p>}
            {here.layout === 'close' && <ul className="names">{GROUP.map((n) => <li key={n}>{n}</li>)}</ul>}
          </>
        )}
      </main>

      {active && <div className="loading" role="status">Loading 3D scenes {Math.round(progress)}%</div>}
      <button className="menu-btn" onClick={() => setMenu(true)} aria-haspopup="dialog">Chapters</button>
      <div className="progress" aria-hidden="true">
        {CHAPTERS.map((c, i) => <span key={i} data-on={i === here.chapter} data-done={i < here.chapter} />)}
      </div>

      {menu && (
        <div className="menu" role="dialog" aria-label="Chapters" onClick={() => setMenu(false)}>
          <ol onClick={(e) => e.stopPropagation()}>
            {CHAPTERS.map((c, i) => (
              <li key={i}>
                <button aria-current={i === here.chapter} onClick={() => { setMenu(false); goTo(firstStop(i)) }}>
                  <span className="num">{pad(i + 1)}</span>{c.group ? `${c.group}: ${c.title}` : c.title}
                </button>
              </li>
            ))}
          </ol>
        </div>
      )}
    </>
  )
}
