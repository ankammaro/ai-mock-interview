import React from 'react'
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Filler,
  Legend,
  LineElement,
  LinearScale,
  PointElement,
  RadialLinearScale,
  Tooltip,
} from 'chart.js'
import { Bar, Doughnut, Line, Radar } from 'react-chartjs-2'

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  RadialLinearScale,
  ArcElement,
  Tooltip,
  Legend,
  Filler
)

const commonFont = { family: 'Inter, system-ui, sans-serif', size: 12 }

export function ScoreTrendChart({ data = [] }) {
  const chartData = {
    labels: data.map((d) => d.label),
    datasets: [
      {
        label: 'Interview Score (%)',
        data: data.map((d) => d.score),
        borderColor: '#4f46e5',
        backgroundColor: 'rgba(79, 70, 229, 0.10)',
        borderWidth: 2.5,
        pointBackgroundColor: '#4f46e5',
        pointBorderColor: '#fff',
        pointBorderWidth: 2,
        pointRadius: 5,
        fill: true,
        tension: 0.35,
      },
    ],
  }

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: {
      y: {
        min: 0,
        max: 100,
        grid: { color: '#f1f5f9' },
        ticks: { font: commonFont, color: '#64748b' },
      },
      x: {
        grid: { display: false },
        ticks: { font: commonFont, color: '#64748b' },
      },
    },
  }

  return <Line data={chartData} options={options} />
}

export function SubjectBarChart({ subjectScores = {}, max = 10, label = 'Avg Score (/10)', color = '#4f46e5' }) {
  const labels = Object.keys(subjectScores)
  const values = Object.values(subjectScores)

  const chartData = {
    labels,
    datasets: [
      {
        label,
        data: values,
        backgroundColor: values.map((v) =>
          v >= max * 0.72 ? '#10b981' : v >= max * 0.55 ? '#f59e0b' : color === '#4f46e5' ? '#f43f5e' : color
        ),
        borderRadius: 8,
        maxBarThickness: 42,
      },
    ],
  }

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: {
      y: {
        min: 0,
        max,
        grid: { color: '#f1f5f9' },
        ticks: { font: commonFont, color: '#64748b' },
      },
      x: {
        grid: { display: false },
        ticks: { font: commonFont, color: '#475569' },
      },
    },
  }

  return <Bar data={chartData} options={options} />
}

export function RubricRadarChart({ rubric = {} }) {
  const chartData = {
    labels: ['Correctness (40%)', 'Relevance (25%)', 'Completeness (20%)', 'Clarity (15%)'],
    datasets: [
      {
        label: 'Your Rubric Avg (/10)',
        data: [
          rubric.correctness || 0,
          rubric.relevance || 0,
          rubric.completeness || 0,
          rubric.clarity || 0,
        ],
        backgroundColor: 'rgba(99, 102, 241, 0.18)',
        borderColor: '#4f46e5',
        borderWidth: 2,
        pointBackgroundColor: '#4f46e5',
      },
    ],
  }

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: {
      r: {
        min: 0,
        max: 10,
        ticks: { stepSize: 2, backdropColor: 'transparent', font: { size: 10 } },
        grid: { color: '#e2e8f0' },
        pointLabels: { font: { ...commonFont, weight: 600 }, color: '#334155' },
      },
    },
  }

  return <Radar data={chartData} options={options} />
}

export function ReadinessDoughnutChart({ bands = {} }) {
  const chartData = {
    labels: ['Ready', 'Developing', 'Needs Training'],
    datasets: [
      {
        data: [bands.Ready || 0, bands.Developing || 0, bands['Needs Training'] || 0],
        backgroundColor: ['#10b981', '#f59e0b', '#f43f5e'],
        borderWidth: 0,
        hoverOffset: 6,
      },
    ],
  }

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    cutout: '66%',
    plugins: {
      legend: {
        position: 'bottom',
        labels: { font: commonFont, color: '#334155', padding: 14, usePointStyle: true },
      },
    },
  }

  return <Doughnut data={chartData} options={options} />
}
