import React from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  BarChart3,
  Brain,
  CheckCircle2,
  FileSearch,
  Gauge,
  Mic,
  ShieldCheck,
  Sparkles,
  Users,
} from 'lucide-react'

const FEATURES = [
  {
    icon: FileSearch,
    title: 'Resume-Grounded Questions',
    desc: 'Upload PDF or DOCX resumes to extract skills, projects, and internships for truly personalized interviews.',
  },
  {
    icon: Gauge,
    title: 'Adaptive Difficulty Engine',
    desc: 'Automatically steps difficulty up or down (Easy → Medium → Hard) based on live rubric performance.',
  },
  {
    icon: Mic,
    title: 'Text & Voice Interviews',
    desc: 'Switch between typed answers and live speech-to-text with spoken questions via SpeechSynthesis.',
  },
  {
    icon: Brain,
    title: 'Rubric-Based Evaluation',
    desc: 'Transparent scoring across Correctness (40%), Relevance (25%), Completeness (20%), and Clarity (15%).',
  },
  {
    icon: BarChart3,
    title: 'Student Improvement Analytics',
    desc: 'Track score growth, strong/weak subjects, rubric trends, and actionable topic recommendations.',
  },
  {
    icon: Users,
    title: 'Placement Officer Portal',
    desc: 'Monitor department readiness, spot subject skill gaps, identify students needing training, and export CSV reports.',
  },
]

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <header className="sticky top-0 z-20 bg-white/85 backdrop-blur border-b border-slate-200/70">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-indigo-600 to-violet-600 text-white flex items-center justify-center shadow-sm">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <span className="font-bold text-slate-900 tracking-tight">PrepPulse AI</span>
              <span className="hidden sm:inline ml-2 text-xs font-medium text-indigo-600 bg-indigo-50 px-2 py-0.5 rounded-full">
                Placement Dept Edition
              </span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Link to="/login" className="text-sm font-semibold text-slate-700 hover:text-indigo-600 px-3 py-2">
              Sign in
            </Link>
            <Link to="/register" className="btn-primary py-2 px-4">
              Get Started <ArrowRight className="w-4 h-4" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden bg-gradient-to-b from-white via-indigo-50/40 to-slate-50 border-b border-slate-200/60">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 lg:py-24 grid lg:grid-cols-12 gap-12 items-center">
          <div className="lg:col-span-7">
            <div className="inline-flex items-center gap-2 rounded-full bg-indigo-50 border border-indigo-200/70 px-3.5 py-1 text-xs font-semibold text-indigo-700 mb-6">
              <ShieldCheck className="w-3.5 h-3.5" />
              AI-Powered Adaptive Mock Interview & Evaluation System
            </div>
            <h1 className="text-4xl sm:text-5xl font-extrabold text-slate-900 tracking-tight leading-[1.12]">
              Prepare smarter for campus placements with{' '}
              <span className="text-transparent bg-clip-text bg-gradient-to-r from-indigo-600 to-violet-600">
                adaptive AI interviews
              </span>
            </h1>
            <p className="mt-5 text-lg text-slate-600 leading-relaxed max-w-2xl">
              Upload your resume, practice realistic Technical, HR, or Mixed interviews in Text or Voice mode,
              receive transparent rubric feedback, and empower your college Placement Department with real-time readiness analytics.
            </p>

            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/register" className="btn-primary px-6 py-3 text-base">
                Student Registration <ArrowRight className="w-4 h-4" />
              </Link>
              <Link to="/login" className="btn-secondary px-6 py-3 text-base">
                Open Demo Portal
              </Link>
            </div>

            <div className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-xs font-medium text-slate-500">
              <span className="flex items-center gap-1.5"><CheckCircle2 className="w-4 h-4 text-emerald-500" /> Hybrid AI (LLM + Offline NLP Rubric)</span>
              <span className="flex items-center gap-1.5"><CheckCircle2 className="w-4 h-4 text-emerald-500" /> PDF/DOCX Resume Parser</span>
              <span className="flex items-center gap-1.5"><CheckCircle2 className="w-4 h-4 text-emerald-500" /> Role-Based Portals</span>
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="card p-6 space-y-5 bg-white/95">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-400">Live Adaptive Preview</span>
                <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
                  ↑ Easy → Medium
                </span>
              </div>
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-100">
                <p className="text-[11px] font-semibold text-indigo-600 uppercase">Q2 · Resume Project · Medium</p>
                <p className="text-sm font-semibold text-slate-900 mt-1">
                  "In your AI Mock Interview Platform, why did you choose FastAPI over Django, and how does your adaptive threshold work?"
                </p>
              </div>
              <div className="grid grid-cols-2 gap-3 text-xs">
                {[
                  ['Correctness (40%)', '8.5 / 10', 'bg-indigo-50 text-indigo-700'],
                  ['Relevance (25%)', '8.8 / 10', 'bg-emerald-50 text-emerald-700'],
                  ['Completeness (20%)', '7.6 / 10', 'bg-amber-50 text-amber-700'],
                  ['Clarity (15%)', '8.4 / 10', 'bg-violet-50 text-violet-700'],
                ].map(([lbl, val, cls]) => (
                  <div key={lbl} className="p-3 rounded-xl border border-slate-100 bg-white">
                    <p className="text-slate-500">{lbl}</p>
                    <p className={`inline-block mt-1 px-2 py-0.5 rounded-md font-bold ${cls}`}>{val}</p>
                  </div>
                ))}
              </div>
              <div className="pt-3 border-t border-slate-100 text-xs text-slate-500">
                <strong className="text-slate-700">Demo accounts ready:</strong> Student (`arjun@college.edu` / `student123`) ·
                Officer (`officer@college.edu` / `officer123`)
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
        <div className="text-center max-w-2xl mx-auto mb-12">
          <h2 className="text-3xl font-bold text-slate-900 tracking-tight">End-to-End Placement Readiness Suite</h2>
          <p className="mt-3 text-slate-600">
            Designed as a complete final-year CSE project uniting AI, NLP, voice interfaces, and department analytics.
          </p>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {FEATURES.map((f) => {
            const Icon = f.icon
            return (
              <div key={f.title} className="card p-6 hover:border-indigo-200 transition">
                <div className="w-11 h-11 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center mb-4">
                  <Icon className="w-5 h-5" />
                </div>
                <h3 className="text-base font-bold text-slate-900">{f.title}</h3>
                <p className="text-sm text-slate-600 mt-2 leading-relaxed">{f.desc}</p>
              </div>
            )
          })}
        </div>
      </section>

      <footer className="border-t border-slate-200/70 bg-white py-6">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-slate-500">
          <span>PrepPulse AI — Final Year CSE Project · College Placement Department</span>
          <span>FastAPI · React · Tailwind CSS · Chart.js · SQLAlchemy</span>
        </div>
      </footer>
    </div>
  )
}
