import React from 'react'

export default function BerriAvatar({ state = 'idle', size = 'lg' }) {
  // state: 'idle' | 'speaking' | 'listening' | 'thinking'
  const px = size === 'sm' ? 84 : 176
  const outerPx = size === 'sm' ? 112 : 224

  const palette = {
    speaking: {
      bg: 'linear-gradient(135deg, #6366f1 0%, #8b5cf6 52%, #22d3ee 100%)',
      glow: '0 0 55px rgba(99, 102, 241, 0.72), 0 0 110px rgba(34, 211, 238, 0.35)',
      ring: 'rgba(129, 140, 248, 0.55)',
      ringOuter: 'rgba(56, 189, 248, 0.35)',
    },
    listening: {
      bg: 'linear-gradient(135deg, #10b981 0%, #14b8a6 55%, #06b6d4 100%)',
      glow: '0 0 55px rgba(16, 185, 129, 0.68), 0 0 100px rgba(20, 184, 166, 0.32)',
      ring: 'rgba(52, 211, 153, 0.55)',
      ringOuter: 'rgba(45, 212, 191, 0.35)',
    },
    thinking: {
      bg: 'linear-gradient(135deg, #f59e0b 0%, #f97316 45%, #6366f1 100%)',
      glow: '0 0 50px rgba(245, 158, 11, 0.62), 0 0 95px rgba(99, 102, 241, 0.3)',
      ring: 'rgba(251, 191, 36, 0.55)',
      ringOuter: 'rgba(251, 146, 60, 0.3)',
    },
    idle: {
      bg: 'linear-gradient(135deg, #4f46e5 0%, #7c3aed 55%, #2563eb 100%)',
      glow: '0 0 42px rgba(99, 102, 241, 0.55), 0 0 84px rgba(124, 58, 237, 0.28)',
      ring: 'rgba(129, 140, 248, 0.42)',
      ringOuter: 'rgba(139, 92, 246, 0.22)',
    },
  }

  const p = palette[state] || palette.idle

  const barHeightsPx =
    state === 'speaking'
      ? [12, 26, 36, 20, 32, 18, 28]
      : state === 'listening'
      ? [10, 20, 28, 34, 24, 16, 10]
      : state === 'thinking'
      ? [8, 14, 8, 14, 8, 14, 8]
      : [6, 10, 14, 18, 14, 10, 6]

  return (
    <div
      style={{
        position: 'relative',
        width: `${outerPx}px`,
        height: `${outerPx}px`,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
      }}
    >
      {/* Subtle outer halo ring */}
      <div
        className={state === 'speaking' || state === 'listening' ? 'animate-ping' : 'animate-pulse'}
        style={{
          position: 'absolute',
          inset: 0,
          borderRadius: '9999px',
          border: `2px solid ${p.ringOuter}`,
          animationDuration: state === 'speaking' || state === 'listening' ? '2s' : '3s',
        }}
      />

      {/* Inner pulsing border ring */}
      <div
        className="animate-pulse"
        style={{
          position: 'absolute',
          width: `${px + 22}px`,
          height: `${px + 22}px`,
          borderRadius: '9999px',
          border: `2px solid ${p.ring}`,
        }}
      />

      {/* Main vibrant AI Orb */}
      <div
        style={{
          position: 'relative',
          width: `${px}px`,
          height: `${px}px`,
          borderRadius: '9999px',
          background: p.bg,
          boxShadow: p.glow,
          border: '2px solid rgba(255,255,255,0.35)',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          overflow: 'hidden',
          transition: 'background 0.4s ease, box-shadow 0.4s ease',
        }}
      >
        {/* Top glossy sheen */}
        <div
          style={{
            position: 'absolute',
            top: '-18%',
            left: '-10%',
            width: '90%',
            height: '58%',
            borderRadius: '9999px',
            background: 'radial-gradient(circle, rgba(255,255,255,0.38) 0%, rgba(255,255,255,0) 70%)',
            pointerEvents: 'none',
          }}
        />

        {/* Expressive AI Eyes */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: size === 'sm' ? '12px' : '22px',
            marginBottom: size === 'sm' ? '8px' : '14px',
            position: 'relative',
            zIndex: 2,
          }}
        >
          {[0, 1].map((eye) => (
            <span
              key={eye}
              className={state === 'thinking' ? 'animate-pulse' : ''}
              style={{
                display: 'block',
                width: size === 'sm' ? '8px' : '15px',
                height:
                  state === 'thinking'
                    ? size === 'sm' ? '4px' : '7px'
                    : size === 'sm' ? '12px' : '22px',
                borderRadius: '9999px',
                backgroundColor: '#ffffff',
                boxShadow: '0 0 14px rgba(255,255,255,0.95)',
                transition: 'height 0.25s ease',
              }}
            />
          ))}
        </div>

        {/* Animated Neural Equalizer Mouth */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: size === 'sm' ? '3px' : '5px',
            height: size === 'sm' ? '22px' : '40px',
            position: 'relative',
            zIndex: 2,
          }}
        >
          {barHeightsPx.map((h, i) => (
            <span
              key={i}
              className={state === 'speaking' || state === 'listening' ? 'animate-pulse' : ''}
              style={{
                display: 'block',
                width: size === 'sm' ? '3px' : '5px',
                height: `${size === 'sm' ? Math.round(h * 0.55) : h}px`,
                borderRadius: '9999px',
                backgroundColor: 'rgba(255,255,255,0.92)',
                boxShadow: '0 0 8px rgba(255,255,255,0.6)',
                transition: 'height 0.2s ease',
                animationDelay: `${i * 90}ms`,
              }}
            />
          ))}
        </div>
      </div>
    </div>
  )
}
