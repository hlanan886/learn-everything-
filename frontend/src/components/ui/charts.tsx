import React from 'react'

// ── Donut Chart (环形进度图) ──────────────────────────────────
export function DonutChart({ percent, size = 80, strokeWidth = 6, label }: {
  percent: number; size?: number; strokeWidth?: number; label?: string
}) {
  const radius = (size - strokeWidth) / 2
  const circ = 2 * Math.PI * radius
  const offset = circ - (percent / 100) * circ
  return (
    <div className="flex flex-col items-center gap-1">
      <svg width={size} height={size} className="transform -rotate-90">
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none"
          stroke="hsl(217,33%,15%)" strokeWidth={strokeWidth} />
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none"
          stroke="url(#grad)" strokeWidth={strokeWidth} strokeDasharray={circ}
          strokeDashoffset={offset} strokeLinecap="round"
          style={{ transition: 'stroke-dashoffset 0.8s ease-out' }} />
        <defs>
          <linearGradient id="grad" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#06b6d4" />
            <stop offset="100%" stopColor="#3b82f6" />
          </linearGradient>
        </defs>
      </svg>
      <span className="text-xs font-mono text-cyan-400 font-bold">{percent}%</span>
      {label && <span className="text-[10px] font-mono text-gray-500">{label}</span>}
    </div>
  )
}

// ── Forgetting Curve (艾宾浩斯遗忘曲线) ──────────────────────
export function ForgettingCurve({ width = 280, height = 120 }: { width?: number; height?: number }) {
  // Ebbinghaus formula: R = e^(-t/S) where S = stability
  const points = Array.from({ length: 30 }, (_, i) => {
    const days = i * 1.5 // 0 to 43.5 days
    const retention = Math.exp(-days / 7) * 100 // S=7 days
    const x = (i / 29) * (width - 40) + 20
    const y = height - 20 - (retention / 100) * (height - 40)
    return { x, y, days: Math.round(days), retention: Math.round(retention) }
  })
  const pathD = points.map((p, i) => (i === 0 ? 'M' : 'L') + p.x.toFixed(0) + ',' + p.y.toFixed(0)).join(' ')
  return (
    <div>
      <svg width={width} height={height} className="w-full">
        {/* Grid lines */}
        {[0, 25, 50, 75, 100].map(v => {
          const y = height - 20 - (v / 100) * (height - 40)
          return (
            <g key={v}>
              <line x1={20} y1={y} x2={width - 20} y2={y} stroke="hsl(217,33%,15%)" strokeWidth={0.5} />
              <text x={16} y={y + 3} textAnchor="end" className="text-[8px]" fill="hsl(215,20%,40%)">{v}%</text>
            </g>
          )
        })}
        {/* Curve */}
        <path d={pathD} fill="none" stroke="#06b6d4" strokeWidth={1.5} />
        {/* Dots */}
        {points.map((p, i) => (i % 5 === 0) && (
          <circle key={i} cx={p.x} cy={p.y} r={2.5} fill="#06b6d4" className="animate-pulse" />
        ))}
        {/* X labels */}
        <text x={width / 2} y={height - 2} textAnchor="middle" className="text-[8px]" fill="hsl(215,20%,40%)">天数</text>
        <text x={width - 16} y={height - 2} textAnchor="end" className="text-[8px]" fill="hsl(215,20%,40%)">{points[points.length - 1].days}d</text>
      </svg>
    </div>
  )
}

// ── Radar Chart (能力雷达图) ─────────────────────────────────
export function RadarChart({ data, size = 140 }: {
  data: Array<{ label: string; value: number; max?: number }>
  size?: number
}) {
  const cx = size / 2, cy = size / 2, radius = size / 2 - 10
  const angles = data.map((_, i) => (i / data.length) * 2 * Math.PI - Math.PI / 2)
  const levels = [0.25, 0.5, 0.75, 1.0]
  const maxVal = Math.max(...data.map(d => d.max || 100), 100)

  const getPoint = (angle: number, ratio: number) => ({
    x: cx + radius * ratio * Math.cos(angle),
    y: cy + radius * ratio * Math.sin(angle),
  })

  return (
    <svg width={size} height={size} className="mx-auto">
      {/* Grid rings */}
      {levels.map(level => {
        const pts = angles.map(a => getPoint(a, level))
        return (
          <polygon key={level} points={pts.map(p => p.x.toFixed(0) + ',' + p.y.toFixed(0)).join(' ')}
            fill="none" stroke="hsl(217,33%,20%)" strokeWidth={0.5} />
        )
      })}
      {/* Axis lines */}
      {angles.map((a, i) => {
        const p = getPoint(a, 1)
        return (
          <line key={i} x1={cx} y1={cy} x2={p.x} y2={p.y} stroke="hsl(217,33%,20%)" strokeWidth={0.5} />
        )
      })}
      {/* Data polygon */}
      <polygon points={data.map((d, i) => {
        const p = getPoint(angles[i], d.value / maxVal)
        return p.x.toFixed(0) + ',' + p.y.toFixed(0)
      }).join(' ')} fill="rgba(6,182,212,0.2)" stroke="#06b6d4" strokeWidth={1.5} />
      {/* Data dots */}
      {data.map((d, i) => {
        const p = getPoint(angles[i], d.value / maxVal)
        return <circle key={i} cx={p.x} cy={p.y} r={3} fill="#06b6d4" />
      })}
      {/* Labels */}
      {data.map((d, i) => {
        const p = getPoint(angles[i], 1.15)
        return (
          <text key={i} x={p.x} y={p.y} textAnchor="middle" dominantBaseline="middle"
            className="text-[8px]" fill="hsl(215,20%,65%)">{d.label}</text>
        )
      })}
    </svg>
  )
}