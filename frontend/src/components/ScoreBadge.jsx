import React from 'react'

export function DifficultyBadge({ level }) {
  const lvl = (level || 'easy').toLowerCase()
  const styles = {
    easy: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    medium: 'bg-amber-50 text-amber-700 border-amber-200',
    hard: 'bg-rose-50 text-rose-700 border-rose-200',
  }
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border capitalize ${styles[lvl] || styles.easy}`}>
      {lvl}
    </span>
  )
}

export function StatusBandBadge({ band }) {
  const map = {
    Ready: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    Developing: 'bg-amber-50 text-amber-700 border-amber-200',
    'Needs Training': 'bg-rose-50 text-rose-700 border-rose-200',
  }
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${map[band] || 'bg-slate-100 text-slate-600 border-slate-200'}`}>
      {band}
    </span>
  )
}

export function ScorePill({ score, outOf = 100 }) {
  const pct = outOf === 10 ? score * 10 : score
  const cls =
    pct >= 75
      ? 'bg-emerald-50 text-emerald-700'
      : pct >= 55
      ? 'bg-amber-50 text-amber-700'
      : 'bg-rose-50 text-rose-700'
  return (
    <span className={`inline-flex items-center px-2.5 py-1 rounded-lg text-xs font-bold ${cls}`}>
      {Number(score || 0).toFixed(1)}/{outOf}
    </span>
  )
}
