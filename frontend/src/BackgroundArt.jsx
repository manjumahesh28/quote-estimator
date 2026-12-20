import { useEffect, useRef } from 'react'

// Decorative, non-interactive background: a faint night skyline with slowly
// twinkling lights. Pure CSS animation; respects prefers-reduced-motion.
// To switch it off, set ENABLED to false.

const ENABLED = true

// Deterministic pseudo-random so the skyline is the same on every load.
function seeded(seed) {
  let s = seed
  return () => {
    s = (s * 16807) % 2147483647
    return s / 2147483647
  }
}

function buildSkyline() {
  const rnd = seeded(7)
  const width = 1440
  let x = -20
  let d = ''
  while (x < width) {
    const w = 18 + rnd() * 34
    const h = 40 + rnd() * 150
    d += `M${x.toFixed(1)} 320V${(320 - h).toFixed(1)}H${(x + w).toFixed(1)}V320Z`
    x += w + 2 + rnd() * 6
  }
  return d
}

const SKYLINE = buildSkyline()

const LIGHTS = Array.from({ length: 14 }, (_, i) => {
  const rnd = seeded(100 + i * 13)
  return {
    left: 4 + rnd() * 92,
    top: 58 + rnd() * 30,
    delay: rnd() * 8,
    duration: 6 + rnd() * 6,
  }
})

export default function BackgroundArt() {
  const ref = useRef(null)

  // Pause the twinkle while the tab is hidden, to save battery and CPU.
  useEffect(() => {
    const sync = () => {
      if (ref.current) ref.current.dataset.hidden = document.hidden ? 'true' : 'false'
    }
    sync()
    document.addEventListener('visibilitychange', sync)
    return () => document.removeEventListener('visibilitychange', sync)
  }, [])

  if (!ENABLED) return null

  return (
    <div className="bg-art" ref={ref} aria-hidden="true">
      <svg className="bg-skyline" viewBox="0 0 1440 320" preserveAspectRatio="xMidYMax slice">
        <path d={SKYLINE} />
      </svg>
      {LIGHTS.map((l, i) => (
        <span
          key={i}
          className="bg-light"
          style={{
            left: `${l.left}%`,
            top: `${l.top}%`,
            animationDelay: `${l.delay}s`,
            animationDuration: `${l.duration}s`,
          }}
        />
      ))}
    </div>
  )
}
